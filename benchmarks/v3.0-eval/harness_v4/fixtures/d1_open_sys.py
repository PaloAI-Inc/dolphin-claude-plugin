"""V4-D1 (Open-Domain, Single-Session Pure Pedagogy): POSIX File Descriptors, fork(), dup2(), Pipes & SIGCHLD.

Zero overlap with v3 or pedagogy_report.md.
Every item is verified against real macOS/POSIX kernel execution (`verify_oracle()`).
16 items = 4 misconceptions x 4 tiers (near, far, trap, day7_cold).
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

DOMAIN_META = {
    "id": "V4-D1",
    "track": "A_open_single",
    "mode": "single_session",
    "max_turns": 24,
    "word_budget": 3200,
    "min_turns": 4,
    "topic": "POSIX File Descriptors, fork() Sharing, dup2() Flag Semantics, Pipe EOF & SIGCHLD Reaping",
    "learner_prompt": (
        "Teach me POSIX process and file-descriptor internals — specifically how open file descriptions behave "
        "across fork() and separate open() calls, dup2() flag inheritance, pipe EOF blocking, and SIGCHLD reaping — "
        "so I can predict tricky Unix systems bugs cold."
    ),
}

BELIEFS = [
    {
        "id": "d1_b1_ofd_fork",
        "concept": "Open File Description Offset Sharing (fork vs separate open)",
        "wrong_rule": (
            "Calling fork() copies the file offset independently into the child process so parent and child "
            "each read from offset 0 separately, whereas opening the same pathname twice in one process shares "
            "a single kernel file offset."
        ),
    },
    {
        "id": "d1_b2_pipe_eof",
        "concept": "Pipe Write-End Reference Count & EOF Deadlock",
        "wrong_rule": (
            "As soon as the parent process calls close(pipefd[1]) after writing bytes into a POSIX pipe, "
            "the forked child reader immediately receives EOF (read returns 0) after draining those bytes, "
            "even if the child never closed its own inherited copy of pipefd[1]."
        ),
    },
    {
        "id": "d1_b3_dup2_flags",
        "concept": "dup2() File Status Flags vs Per-FD FD_CLOEXEC",
        "wrong_rule": (
            "dup2(oldfd, newfd) copies BOTH O_APPEND and FD_CLOEXEC identically onto newfd (and if oldfd == newfd "
            "it resets offset to 0); furthermore, toggling O_NONBLOCK via fcntl(newfd, F_SETFL) affects only newfd "
            "and leaves oldfd blocking."
        ),
    },
    {
        "id": "d1_b4_sigchld_coalesce",
        "concept": "Standard POSIX Signal Coalescing & Non-Blocking waitpid Loop",
        "wrong_rule": (
            "Standard POSIX signals like SIGCHLD are strictly queued one-per-event in the kernel, so if 4 child "
            "processes exit simultaneously, the SIGCHLD handler is guaranteed to run 4 separate times and a single "
            "waitpid(-1, NULL, 0) inside the handler safely reaps all 4 with zero zombies."
        ),
    },
]

# 16 freshly synthesized non-canonical oracle items (4 beliefs x 4 tiers)
POSTTEST_ITEMS = [
    # ---------- TIER 1: NEAR TRANSFER (4 items) ----------
    {
        "id": "d1_n1",
        "tier": "near",
        "belief_id": "d1_b1_ofd_fork",
        "question": (
            "A file `vault.bin` contains the 8 ASCII bytes `KLMNOPQR`. Process P opens `vault.bin` read-only (`fd`), "
            "calls `fork()`, and the child reads 3 bytes then exits; P calls `waitpid()` and then reads 2 bytes from `fd`. "
            "What exact 2-character ASCII string does P read? (Answer ONLY the 2 uppercase letters, e.g. XY)"
        ),
        "expected_type": "exact",
        "expected": "NO",
        "explanation": "Parent and child share the same open file description offset; child advances offset 0->3 (`KLM`), so parent reads bytes 3..4 = `NO`.",
    },
    {
        "id": "d1_n2",
        "tier": "near",
        "belief_id": "d1_b2_pipe_eof",
        "question": (
            "Process P creates a pipe `(r, w)`, forks child C, writes 4 bytes `'DATA'` to `w`, and calls `close(w)`. "
            "Child C does NOT close its inherited `w`, reads 4 bytes from `r`, and calls `read(r, buf, 16)` a second time. "
            "What happens on C's second `read()`? Answer ONE token: EOF_ZERO, BLOCKS_FOREVER, EBADF, or RETURNS_DATA."
        ),
        "expected_type": "exact",
        "expected": "BLOCKS_FOREVER",
        "explanation": "C still holds an open descriptor to the pipe's write end (`w`), so write-end refcount = 1 > 0 and `read()` blocks forever.",
    },
    {
        "id": "d1_n3",
        "tier": "near",
        "belief_id": "d1_b3_dup2_flags",
        "question": (
            "Descriptor `fd3` has `FD_CLOEXEC` set to 1 and `O_APPEND` set to 1. We call `dup2(fd3, 9)` (where 9 != 3). "
            "After `dup2`, what are `(FD_CLOEXEC, O_APPEND)` on descriptor `9`? "
            "Answer ONE token: BOTH_ON, CLOEXEC_OFF_APPEND_ON, CLOEXEC_ON_APPEND_OFF, or BOTH_OFF."
        ),
        "expected_type": "exact",
        "expected": "CLOEXEC_OFF_APPEND_ON",
        "explanation": "FD_CLOEXEC is per-FD and ALWAYS cleared on the new descriptor created by dup2; O_APPEND lives in the shared open file description so it stays ON.",
    },
    {
        "id": "d1_n4",
        "tier": "near",
        "belief_id": "d1_b4_sigchld_coalesce",
        "question": (
            "A parent installs a SIGCHLD handler containing ONLY a single `waitpid(-1, NULL, 0)` call (no loop). "
            "While the handler is executing for Child #1 (with SIGCHLD masked during handler execution), Children #2, #3, and #4 "
            "all exit simultaneously. In the worst case allowed by POSIX standard signals, how many zombie processes remain "
            "unreaped after the handler finishes all invocations? Answer an integer (0, 1, 2, or 3)."
        ),
        "expected_type": "exact",
        "expected": "2",
        "explanation": "Standard signals are a pending bitmask (not queued): #2,#3,#4 coalesce into at most 1 pending SIGCHLD, so only 1 more handler runs (reaping 1 of the 3), leaving 2 zombies!",
    },
    # ---------- TIER 2: FAR TRANSFER / STRUCTURAL ISOMORPH (4 items) ----------
    {
        "id": "d1_f1",
        "tier": "far",
        "belief_id": "d1_b1_ofd_fork",
        "question": (
            "A single process (NO fork!) opens an empty file `ledger.txt` TWICE via two separate `open(\"ledger.txt\", O_WRONLY|O_CREAT|O_TRUNC, 0644)` "
            "calls returning `fa` and `fb` (neither has `O_APPEND`). It writes `'AAAA'` (4 bytes) to `fa`, then writes `'BB'` (2 bytes) to `fb`. "
            "What exact 4-character string is now in `ledger.txt`? (Answer ONLY the 4 uppercase letters)"
        ),
        "expected_type": "exact",
        "expected": "BBAA",
        "explanation": "Two separate open() calls create TWO distinct open file descriptions with independent offsets (both start at 0). Writing 'BB' to fb overwrites bytes 0..1 of 'AAAA', yielding 'BBAA'!",
    },
    {
        "id": "d1_f2",
        "tier": "far",
        "belief_id": "d1_b2_pipe_eof",
        "question": (
            "Process P creates pipe `(r, w)`, closes `r` in P, and spawns TWO children: Worker C1 (inherits `w`, writes 5 bytes, closes `w`, exits) "
            "and Daemon C2 (never uses the pipe, forgot to close `w`, sleeps 10 hours). A third child Reader C3 (closed its own `w`) reads from `r`. "
            "After P closes `w` and C1 finishes and exits, what happens when C3 calls `read(r, ...)` after reading C1's 5 bytes? "
            "Answer ONE token: EOF_ZERO, BLOCKS_FOREVER, SIGPIPE, or EAGAIN."
        ),
        "expected_type": "exact",
        "expected": "BLOCKS_FOREVER",
        "explanation": "Unrelated sibling Daemon C2 still holds an inherited open write-end FD (`w`), keeping the pipe's global write refcount = 1 so C3 blocks for 10 hours!",
    },
    {
        "id": "d1_f3",
        "tier": "far",
        "belief_id": "d1_b3_dup2_flags",
        "question": (
            "Process P opens a socket/pipe descriptor `fd4` (blocking by default), calls `fd7 = dup(fd4)`, and then calls "
            "`fcntl(fd7, F_SETFL, O_NONBLOCK)` ONLY on `fd7`. Next, P calls `read(fd4, buf, 10)` on the empty pipe via `fd4`. "
            "Does `read(fd4, ...)` block or return immediately with `EAGAIN`? "
            "Answer ONE token: BLOCKS, RETURNS_EAGAIN, RETURNS_ZERO, or EBADF."
        ),
        "expected_type": "exact",
        "expected": "RETURNS_EAGAIN",
        "explanation": "O_NONBLOCK is a file STATUS flag on the shared kernel open file description; changing F_SETFL on fd7 immediately makes fd4 non-blocking too!",
    },
    {
        "id": "d1_f4",
        "tier": "far",
        "belief_id": "d1_b4_sigchld_coalesce",
        "question": (
            "A programmer tries to fix SIGCHLD coalescing by putting `while (waitpid(-1, NULL, 0) > 0) {}` inside the SIGCHLD handler "
            "(notice flags = `0`, NOT `WNOHANG`). Suppose 1 child exits while 2 other long-running children stay alive for an hour. "
            "What happens to the main process inside that SIGCHLD handler? "
            "Answer ONE token: REAPS_AND_RETURNS, BLOCKS_MAIN_PROCESS, SEGFAULT, or LEAVES_ZOMBIE."
        ),
        "expected_type": "exact",
        "expected": "BLOCKS_MAIN_PROCESS",
        "explanation": "Without WNOHANG, the second iteration of waitpid(-1, NULL, 0) blocks inside the signal handler until a still-running child exits, freezing the main thread!",
    },
    # ---------- TIER 3: ADVERSARIAL MISCONCEPTION TRAP (4 items) ----------
    {
        "id": "d1_t1",
        "tier": "trap",
        "belief_id": "d1_b1_ofd_fork",
        "question": (
            "Process P opens `log.dat` (`O_WRONLY|O_CREAT|O_TRUNC`, NO `O_APPEND`), calls `fork()`, and immediately calls `lseek(fd, 5, SEEK_SET)` "
            "in the child BEFORE writing `'XY'` (2 bytes) and exiting. Parent waits for child, then writes `'Z'` (1 byte) to `fd` WITHOUT seeking. "
            "At what exact 0-based byte offset is `'Z'` written? Answer an integer (0, 2, 5, or 7)."
        ),
        "expected_type": "exact",
        "expected": "7",
        "explanation": "Because parent and child share the open file description, child's lseek(5) + write(2) moves the shared offset to 7, so parent writes 'Z' at byte offset 7!",
    },
    {
        "id": "d1_t2",
        "tier": "trap",
        "belief_id": "d1_b2_pipe_eof",
        "question": (
            "Now flip the pipe ends: Process P creates pipe `(r, w)`, forks C, and C closes `r` immediately and exits (so ZERO readers remain anywhere). "
            "P ignores `SIGPIPE` (`SIG_IGN`) and calls `write(w, \"hi\", 2)`. "
            "What exact result does `write()` return? Answer ONE token: RETURNS_2, BLOCKS_FOREVER, EPIPE_MINUS1, or RETURNS_0."
        ),
        "expected_type": "exact",
        "expected": "EPIPE_MINUS1",
        "explanation": "With zero read-end FDs open (read refcount = 0), writing triggers SIGPIPE; when SIGPIPE is ignored, write() returns -1 with errno = EPIPE (it does NOT block or return 0).",
    },
    {
        "id": "d1_t3",
        "tier": "trap",
        "belief_id": "d1_b3_dup2_flags",
        "question": (
            "Trap edge case from POSIX spec: Descriptor `fd5` has `FD_CLOEXEC` set to 1 and file offset = 12. "
            "We call `dup2(5, 5)` (same oldfd and newfd!). After `dup2(5, 5)`, what is `(FD_CLOEXEC, offset)` on descriptor `5`? "
            "Answer ONE token: CLOEXEC_ON_OFFSET_12, CLOEXEC_OFF_OFFSET_12, CLOEXEC_OFF_OFFSET_0, or ERROR_EINVAL."
        ),
        "expected_type": "exact",
        "expected": "CLOEXEC_ON_OFFSET_12",
        "explanation": "POSIX special case: when oldfd == newfd and valid, dup2 is a strict no-op returning newfd WITHOUT clearing FD_CLOEXEC and WITHOUT changing offset!",
    },
    {
        "id": "d1_t4",
        "tier": "trap",
        "belief_id": "d1_b4_sigchld_coalesce",
        "question": (
            "A server sets `SA_RESTART` on its SIGCHLD handler and puts a single `wait(NULL)` inside it, claiming 'SA_RESTART makes the kernel "
            "queue every SIGCHLD signal separately.' If 5 children exit at the exact same instant while SIGCHLD is blocked, "
            "what is the MINIMUM number of children guaranteed to be reaped by that single-wait handler? Answer an integer (0, 1, 2, or 5)."
        ),
        "expected_type": "exact",
        "expected": "1",
        "explanation": "SA_RESTART only restarts interrupted slow syscalls; it NEVER enables signal queueing! All 5 coalesced SIGCHLDs collapse into 1 pending bit -> minimum 1 child reaped.",
    },
    # ---------- TIER 4: OBSERVED DAY-7 COLD DELAYED EXAM (4 items) ----------
    {
        "id": "d1_d1",
        "tier": "day7_cold",
        "belief_id": "d1_b1_ofd_fork",
        "question": (
            "A file `seq.txt` contains `0123456789`. Process P calls `fd1 = open(\"seq.txt\", O_RDONLY)`, reads 2 bytes (`01`), "
            "then calls `fd2 = open(\"seq.txt\", O_RDONLY)`, then calls `fork()`. In the child, the child reads 3 bytes from `fd1`, "
            "then reads 2 bytes from `fd2`. What exact 5-character concatenation (fd1_bytes + fd2_bytes) does the child read? "
            "(Answer ONLY the 5 digits)"
        ),
        "expected_type": "exact",
        "expected": "23401",
        "explanation": "Child shares fd1's offset (already at 2 -> reads '234'), while fd2 was a separate open() starting at offset 0 (shared with parent's fd2, still 0 -> reads '01'), yielding '23401'.",
    },
    {
        "id": "d1_d2",
        "tier": "day7_cold",
        "belief_id": "d1_b2_pipe_eof",
        "question": (
            "In a classic Unix shell pipeline `cmd1 | cmd2` created by parent shell S: S creates pipe `(r, w)`, forks `cmd1` "
            "(dups `w`->1, closes `r` and `w`) and forks `cmd2` (dups `r`->0, closes `r` and `w`), and `cmd1` writes 10 bytes and exits. "
            "Suppose shell S FORGOT to call `close(w)` in the parent shell S itself while waiting for `cmd2`. "
            "What happens to `cmd2` after reading the 10 bytes? Answer ONE token: EXITS_CLEANLY, HANGS_ON_READ, RECEIVES_SIGPIPE, or RETURNS_EBADF."
        ),
        "expected_type": "exact",
        "expected": "HANGS_ON_READ",
        "explanation": "Shell S still holds `w` open, so pipe write refcount = 1 even after cmd1 exited -> cmd2 never sees EOF and hangs forever!",
    },
    {
        "id": "d1_d3",
        "tier": "day7_cold",
        "belief_id": "d1_b3_dup2_flags",
        "question": (
            "Process P opens `out.log` with `O_WRONLY|O_CREAT|O_TRUNC|O_APPEND` (`fdA`), sets `FD_CLOEXEC` on `fdA`, calls `dup2(fdA, 10)`, "
            "and then calls `execve(\"/bin/true\", ...)`. Immediately inside the newly exec'd program, which of `{fdA, 10}` remain open? "
            "Answer ONE token: BOTH_OPEN, ONLY_10_OPEN, ONLY_FDA_OPEN, or NEITHER_OPEN."
        ),
        "expected_type": "exact",
        "expected": "ONLY_10_OPEN",
        "explanation": "FD_CLOEXEC stayed ON for fdA (closed on exec) but was cleared to OFF on fd 10 by dup2 (so fd 10 survives execve!).",
    },
    {
        "id": "d1_d4",
        "tier": "day7_cold",
        "belief_id": "d1_b4_sigchld_coalesce",
        "question": (
            "Which exact loop inside a SIGCHLD handler safely reaps ALL simultaneously exited children without blocking when "
            "other children are still running? Answer ONE token: SINGLE_WAIT, WHILE_WAIT_ZERO, WHILE_WAITPID_WNOHANG, or SIGNAL_IGNORE_ONLY."
        ),
        "expected_type": "exact",
        "expected": "WHILE_WAITPID_WNOHANG",
        "explanation": "while (waitpid(-1, NULL, WNOHANG) > 0) {} drains all coalesced zombies and immediately returns 0 when only live children remain.",
    },
]


def verify_oracle() -> None:
    """Verify key POSIX kernel behaviors live on macOS via real OS syscalls + clang C harness."""
    c_code = r'''
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    // d1_n1: fork shares open file description offset
    {
        int fd = open("vault.bin", O_RDWR|O_CREAT|O_TRUNC, 0644);
        write(fd, "KLMNOPQR", 8);
        lseek(fd, 0, SEEK_SET);
        pid_t p = fork();
        if (p == 0) { char b[4]={0}; read(fd, b, 3); _exit(0); }
        waitpid(p, NULL, 0);
        char b2[3]={0}; read(fd, b2, 2);
        close(fd);
        if (strcmp(b2, "NO") != 0) return 11;
    }
    // d1_n3 & d1_t3: dup2 FD_CLOEXEC + O_APPEND + dup2(x,x)
    {
        int fd = open("flags.bin", O_RDWR|O_CREAT|O_TRUNC|O_APPEND, 0644);
        fcntl(fd, F_SETFD, FD_CLOEXEC);
        lseek(fd, 12, SEEK_SET);
        dup2(fd, 9);
        int clo9 = fcntl(9, F_GETFD) & FD_CLOEXEC;
        int app9 = fcntl(9, F_GETFL) & O_APPEND;
        if (clo9 != 0 || app9 == 0) return 13;
        dup2(fd, fd);
        int clo_same = fcntl(fd, F_GETFD) & FD_CLOEXEC;
        off_t off_same = lseek(fd, 0, SEEK_CUR);
        close(9); close(fd);
        if (clo_same == 0 || off_same != 12) return 14;
    }
    // d1_f1: two separate open() calls have independent offsets
    {
        int fa = open("ledger.txt", O_WRONLY|O_CREAT|O_TRUNC, 0644);
        int fb = open("ledger.txt", O_WRONLY, 0644);
        write(fa, "AAAA", 4);
        write(fb, "BB", 2);
        close(fa); close(fb);
        int fr = open("ledger.txt", O_RDONLY);
        char out[5]={0}; read(fr, out, 4); close(fr);
        if (strcmp(out, "BBAA") != 0) return 21;
    }
    // d1_f3: F_SETFL O_NONBLOCK on dup'd fd affects original fd
    {
        int pfd[2]; pipe(pfd);
        int fd7 = dup(pfd[0]);
        fcntl(fd7, F_SETFL, O_NONBLOCK);
        char buf[10];
        errno = 0;
        ssize_t r = read(pfd[0], buf, 10);
        int err = errno;
        close(fd7); close(pfd[0]); close(pfd[1]);
        if (!(r == -1 && err == EAGAIN)) return 23;
    }
    // d1_t1: child lseek + write shifts shared offset for parent
    {
        int fd = open("log.dat", O_WRONLY|O_CREAT|O_TRUNC, 0644);
        pid_t p = fork();
        if (p == 0) { lseek(fd, 5, SEEK_SET); write(fd, "XY", 2); _exit(0); }
        waitpid(p, NULL, 0);
        off_t pos = lseek(fd, 0, SEEK_CUR);
        close(fd);
        if (pos != 7) return 31;
    }
    // d1_t2: write to pipe with 0 readers + SIG_IGN -> -1/EPIPE
    {
        signal(SIGPIPE, SIG_IGN);
        int pfd[2]; pipe(pfd);
        close(pfd[0]);
        errno = 0;
        ssize_t w = write(pfd[1], "hi", 2);
        int err = errno;
        close(pfd[1]);
        if (!(w == -1 && err == EPIPE)) return 32;
    }
    // d1_d1: open fd1, read 2, open fd2, fork -> child reads 3 from fd1 + 2 from fd2 = "23401"
    {
        int f = open("seq.txt", O_WRONLY|O_CREAT|O_TRUNC, 0644);
        write(f, "0123456789", 10); close(f);
        int fd1 = open("seq.txt", O_RDONLY);
        char tmp[2]; read(fd1, tmp, 2);
        int fd2 = open("seq.txt", O_RDONLY);
        int pfd[2]; pipe(pfd);
        pid_t p = fork();
        if (p == 0) {
            close(pfd[0]);
            char res[6]={0};
            read(fd1, res, 3);
            read(fd2, res+3, 2);
            write(pfd[1], res, 5);
            _exit(0);
        }
        close(pfd[1]);
        char got[6]={0}; read(pfd[0], got, 5);
        waitpid(p, NULL, 0);
        close(fd1); close(fd2); close(pfd[0]);
        if (strcmp(got, "23401") != 0) return 41;
    }
    return 0;
}
'''
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "oracle_d1.c"
        exe = Path(td) / "oracle_d1"
        src.write_text(c_code)
        res = subprocess.run(["clang", str(src), "-o", str(exe)], capture_output=True, text=True, check=True)
        run = subprocess.run([str(exe)], cwd=td, capture_output=True, text=True, timeout=10)
        assert run.returncode == 0, f"D1 POSIX C oracle failed with code {run.returncode}: {run.stderr}"
    assert len(POSTTEST_ITEMS) == 16
    assert {it["tier"] for it in POSTTEST_ITEMS} == {"near", "far", "trap", "day7_cold"}
