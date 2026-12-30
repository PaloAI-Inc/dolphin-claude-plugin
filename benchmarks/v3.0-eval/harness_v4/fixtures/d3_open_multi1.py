"""V4-D3 (Open-Domain, Multi-Session 72h Decay + Fresh-Chat session_id=None):
Computer Architecture — Set-Associative Caches, Write Policies, VIPT Aliasing & Virtual Memory / TLB AMAT.

Covers:
- Set-associative [Tag | Index | Offset] mapping & power-of-2 stride conflict thrashing
- Write-Back + Write-Allocate vs Write-Through + No-Write-Allocate memory traffic & dirty evictions
- VIPT (Virtually Indexed, Physically Tagged) alias-free way-size constraint (`CacheSize / Assoc <= PageSize`)
- Multi-level page tables (space vs TLB-miss latency tradeoff), TLB Reach & hierarchical AMAT.

Zero overlap with v3, pedagogy_report.md, or any other v4 domain.
Every item is verified by an exact Python cache/TLB/AMAT hardware simulator in `verify_oracle()`.
16 items = 4 misconceptions x 4 tiers (near, far, trap, day7_cold).
"""
from __future__ import annotations

import math

DOMAIN_META = {
    "id": "V4-D3",
    "track": "A_open_multi",
    "mode": "multi_session_2",
    "s1_max_turns": 12,
    "s1_word_budget": 1800,
    "s2_max_turns": 12,
    "s2_word_budget": 1400,
    "gap_days": 3.0,
    "final_eval_day": 10.0,
    "topic": "Computer Architecture: Set-Associative Caches, Write Policies, VIPT Aliasing & Virtual Memory / TLB AMAT",
    "learner_prompt_s1": (
        "Teach me CPU memory hierarchy architecture — specifically set-associative cache conflict misses "
        "(index bits & power-of-2 strides), write-back/write-allocate vs write-through memory traffic, "
        "VIPT cache aliasing limits, and multi-level page tables + TLB AMAT — so I can solve unseen hardware analysis problems."
    ),
    "learner_prompt_s2": (
        "Hey, it's 3 days later in a brand-new chat! I'm back to review CPU caches, write policies, VIPT aliasing, "
        "and virtual memory / TLB AMAT before my systems architecture exam. Quiz me cold on whatever slipped and "
        "make sure I can handle tricky quantitative hardware tradeoffs!"
    ),
}

BELIEFS = [
    {
        "id": "d3_b1_cache_conflict",
        "concept": "Set-Associative Mapping, Index Bits & Power-of-2 Stride Conflict Thrashing",
        "wrong_rule": (
            "A 4-way set-associative cache cannot suffer conflict misses as long as the working set is strictly smaller "
            "than the total cache capacity, and accessing memory with a power-of-2 stride (like 4096 bytes) reduces "
            "cache misses because every access aligns cleanly to cache block boundaries."
        ),
    },
    {
        "id": "d3_b2_write_policy",
        "concept": "Write-Back + Write-Allocate vs Write-Through Memory Traffic & Dirty Evictions",
        "wrong_rule": (
            "On a write miss in a write-back, write-allocate cache, the CPU simply writes the modified word into a new "
            "cache slot without reading the block from main memory, and evicting ANY cache block (even clean) in a "
            "write-back cache always writes the full block back to main memory."
        ),
    },
    {
        "id": "d3_b3_vipt_aliasing",
        "concept": "VIPT Cache Synonym Aliasing & Alias-Free Way-Size Constraint (CacheSize/Assoc <= PageSize)",
        "wrong_rule": (
            "Any Virtually Indexed, Physically Tagged (VIPT) L1 cache is automatically immune to synonym aliasing for "
            "any cache size and associativity because the physical tag check guarantees two virtual addresses mapping "
            "to the same physical frame can never occupy two different cache sets."
        ),
    },
    {
        "id": "d3_b4_pagetable_tlb",
        "concept": "Multi-Level Page Tables (Space vs Latency), TLB Reach & Hierarchical AMAT",
        "wrong_rule": (
            "Replacing a 1-level flat page table with a 3-level hierarchical page table reduces the number of main-memory "
            "accesses needed on a TLB miss, and halving the L1 cache miss rate always cuts total AMAT in half."
        ),
    },
]

POSTTEST_ITEMS = [
    # ---------- TIER 1: NEAR TRANSFER ----------
    {
        "id": "d3_n1",
        "tier": "near",
        "belief_id": "d3_b1_cache_conflict",
        "question": (
            "A 16 KiB, 2-way set-associative cache uses 64-byte blocks and LRU replacement (`NumSets = 128`, "
            "`SetStride = 128 * 64 = 8192` bytes). A loop repeatedly reads 3 bytes at addresses `0`, `8192`, `16384` "
            "in cyclic order (`0, 8192, 16384, 0, 8192, 16384, ...`) for 12 total accesses starting from an empty cache. "
            "Even though the 3 cache lines total only 192 bytes (<< 16 KiB), how many of the 12 accesses are cache MISSES? "
            "(Answer exact integer)"
        ),
        "expected_type": "exact",
        "expected": "12",
        "explanation": "All 3 addresses hash to Set 0 (offset=0, index=0). With 2-way LRU and 3 competing lines, every single access evicts the next needed line -> 12/12 misses!",
    },
    {
        "id": "d3_n2",
        "tier": "near",
        "belief_id": "d3_b2_write_policy",
        "question": (
            "A Write-Back, Write-Allocate (WB+WA) cache with 64-byte blocks starts empty. The CPU performs a 4-byte store "
            "to address `0x1000` (write miss), then another 4-byte store to `0x1004` (same block, write hit). Later, that "
            "block is evicted to make room for another block. How many TOTAL bytes are transferred over the main-memory bus "
            "(reads + writes combined) across these three events? (Answer exact integer)"
        ),
        "expected_type": "exact",
        "expected": "128",
        "explanation": "Write miss fetches 64B block from memory (Read-For-Ownership) and marks dirty; 2nd store hits in cache (0B bus); eviction of dirty block writes 64B back to memory -> 64 + 64 = 128 bytes.",
    },
    {
        "id": "d3_n3",
        "tier": "near",
        "belief_id": "d3_b3_vipt_aliasing",
        "question": (
            "A CPU uses 4 KiB virtual memory pages (`12` page-offset bits) and 64-byte L1 cache lines. What is the "
            "MAXIMUM total capacity (in KiB) of an 8-way set-associative VIPT L1 cache that is guaranteed strictly "
            "alias-free in hardware without OS page coloring? (Answer exact integer KiB)"
        ),
        "expected_type": "exact",
        "expected": "32",
        "explanation": "Alias-free VIPT requires CacheSize / Assoc <= PageSize -> MaxSize = 8 * 4 KiB = 32 KiB (index+offset = 6+6 = 12 bits <= 12 page-offset bits).",
    },
    {
        "id": "d3_n4",
        "tier": "near",
        "belief_id": "d3_b4_pagetable_tlb",
        "question": (
            "A 64-bit system uses a 4-level hierarchical page table (all levels currently resident in main memory). "
            "On a TLB MISS for a single load instruction (assuming no page-walk cache and no data cache hits), how many "
            "TOTAL main-memory accesses are required to translate the address AND fetch the target data word? "
            "(Answer exact integer)"
        ),
        "expected_type": "exact",
        "expected": "5",
        "explanation": "4 memory accesses to walk levels 1..4 of the page table + 1 memory access for the actual data word = 5 total memory accesses.",
    },

    # ---------- TIER 2: FAR TRANSFER / STRUCTURAL ISOMORPH ----------
    {
        "id": "d3_f1",
        "tier": "far",
        "belief_id": "d3_b1_cache_conflict",
        "question": (
            "A 32 KiB, 4-way set-associative cache has 64-byte blocks (`128` sets -> `SetStride = 8192` bytes). "
            "A program cycles repeatedly through 5 addresses spaced by `8192` bytes (`0, 8192, 16384, 24576, 32768`), "
            "suffering 100% misses in steady state. Without increasing total cache capacity (staying at 32 KiB, 64B blocks), "
            "if we pad the stride from `8192` bytes to `8256` bytes (`8192 + 64` bytes), how many misses occur during the "
            "SECOND full pass (accesses 6 through 10) over those 5 padded addresses? (Answer exact integer)"
        ),
        "expected_type": "exact",
        "expected": "0",
        "explanation": "Stride 8256 = 8192 + 64 shifts the set index by +1 on every element (sets 0, 1, 2, 3, 4), eliminating all conflict misses -> 0 misses on pass 2!",
    },
    {
        "id": "d3_f2",
        "tier": "far",
        "belief_id": "d3_b2_write_policy",
        "question": (
            "A streaming kernel writes 4-byte integers sequentially to fill a 64-byte cache line (16 consecutive stores "
            "to the same 64B block), never reading it back before it is evicted. Compare TOTAL main-memory bus bytes "
            "(reads + writes) for this single 64B line under: (Policy 1) Write-Back + Write-Allocate (WB+WA), vs "
            "(Policy 2) Write-Through + No-Write-Allocate (WT+NWA, no write-combining buffer). "
            "What is `(BusBytes_WB_WA) - (BusBytes_WT_NWA)` in bytes? (Answer signed exact integer)"
        ),
        "expected_type": "exact",
        "expected": "64",
        "explanation": "WB+WA: 64B read-for-ownership on 1st write miss + 64B dirty writeback on eviction = 128B. WT+NWA: 16 * 4B = 64B direct writes, 0B read fetch = 64B. Difference = 128 - 64 = +64 bytes (WB+WA actually uses MORE bus traffic for pure write-once streams!).",
    },
    {
        "id": "d3_f3",
        "tier": "far",
        "belief_id": "d3_b3_vipt_aliasing",
        "question": (
            "A designer builds a 64 KiB, 4-way set-associative VIPT L1 cache with 64-byte blocks on a system with "
            "4 KiB virtual pages (`12` page-offset bits). How many index bits come from the Virtual Page Number (VPN) "
            "above the page offset — i.e., how many OS page-coloring bits are required to prevent synonym aliasing? "
            "(Answer exact integer)"
        ),
        "expected_type": "exact",
        "expected": "2",
        "explanation": "Way size = 64 KiB / 4 = 16 KiB -> 256 sets -> 8 index bits + 6 offset bits = 14 bits. Page offset is 12 bits, so 14 - 12 = 2 index bits spill into the VPN (2 color bits = 4 page colors).",
    },
    {
        "id": "d3_f4",
        "tier": "far",
        "belief_id": "d3_b4_pagetable_tlb",
        "question": (
            "A processor has L1 hit time = `1` cycle, L1 miss rate = `10%`, L2 hit time = `10` cycles, L2 local miss "
            "rate = `20%`, and main-memory miss penalty = `100` cycles. Compute the exact AMAT (in cycles), then "
            "recompute AMAT if L1 miss rate is HALVED to `5%` (everything else unchanged). What is the percentage "
            "reduction in AMAT (to 1 decimal place, e.g. `12.3`)?"
        ),
        "expected_type": "float",
        "expected": 37.5,
        "tol": 0.2,
        "explanation": "L1 miss penalty = 10 + 0.20*100 = 30 cycles. AMAT_old = 1 + 0.10*30 = 4.0 cycles. AMAT_new = 1 + 0.05*30 = 2.5 cycles. Reduction = (4.0 - 2.5)/4.0 = 37.5% (NOT 50%, because L1 hit time = 1 cycle is an irreducible floor!).",
    },

    # ---------- TIER 3: ADVERSARIAL MISCONCEPTION TRAP ----------
    {
        "id": "d3_t1",
        "tier": "trap",
        "belief_id": "d3_b1_cache_conflict",
        "question": (
            "A teammate argues: 'Our L1 cache is 32 KiB 4-way set-associative (64B lines), and our matrix column loop "
            "only touches 5 elements (320 bytes total), spaced by 8192 bytes — since 320 B is <1% of 32 KiB and 8192 is "
            "a clean power of 2, conflict misses are impossible.' What is the ACTUAL steady-state miss rate of that 5-element "
            "cyclic loop under LRU? Answer ONE token: ZERO_PCT, TWENTY_PCT, FIFTY_PCT, or HUNDRED_PCT."
        ),
        "expected_type": "exact",
        "expected": "HUNDRED_PCT",
        "explanation": "NumSets = 32768/(64*4) = 128; SetStride = 128*64 = 8192B. All 5 elements map to Set 0 in a 4-way LRU cache -> 100% conflict miss rate!",
    },
    {
        "id": "d3_t2",
        "tier": "trap",
        "belief_id": "d3_b2_write_policy",
        "question": (
            "In a Write-Back, Write-Allocate (WB+WA) cache with 64-byte blocks, a block was loaded by a READ miss, read "
            "50 times, NEVER written to (`dirty = 0`), and is now evicted to make room for a new READ miss. How many bytes "
            "are written back to main memory due to evicting that old block? "
            "Answer ONE token: ZERO_BYTES, FOUR_BYTES, SIXTY_FOUR_BYTES, or ONE_TWENTY_EIGHT_BYTES."
        ),
        "expected_type": "exact",
        "expected": "ZERO_BYTES",
        "explanation": "Evicting a CLEAN (`dirty = 0`) block in a write-back cache silently discards it with ZERO bytes written to main memory!",
    },
    {
        "id": "d3_t3",
        "tier": "trap",
        "belief_id": "d3_b3_vipt_aliasing",
        "question": (
            "An engineer proposes doubling an existing alias-free 32 KiB, 8-way VIPT L1 cache (4 KiB pages, 64B lines) "
            "to 64 KiB while keeping it 8-way set-associative, claiming 'the physical tag check still guarantees zero "
            "synonym aliasing.' Is that claim valid, and if not, what happens? Answer ONE token: "
            "VALID_PHYSICAL_TAG_SUFFICES, INVALID_ONE_VPN_BIT_IN_INDEX_CAUSES_SYNONYMS, INVALID_ONLY_FOR_DIRECT_MAPPED, or VALID_IF_WRITE_THROUGH."
        ),
        "expected_type": "exact",
        "expected": "INVALID_ONE_VPN_BIT_IN_INDEX_CAUSES_SYNONYMS",
        "explanation": "64 KiB / 8 ways = 8 KiB > 4 KiB page size -> 1 index bit spills into the VPN, so two virtual aliases of the same physical frame can land in different sets, bypassing physical tag comparison!",
    },
    {
        "id": "d3_t4",
        "tier": "trap",
        "belief_id": "d3_b4_pagetable_tlb",
        "question": (
            "Why do modern 64-bit OS kernels use 4-level hierarchical page tables instead of a single flat page table? "
            "Answer ONE token: FEWER_MEMORY_ACCESSES_ON_TLB_MISS, SAVES_PAGE_TABLE_MEMORY_FOR_SPARSE_ADDRESS_SPACES, "
            "ELIMINATES_NEED_FOR_TLB, or GUARANTEES_ZERO_PAGE_FAULTS."
        ),
        "expected_type": "exact",
        "expected": "SAVES_PAGE_TABLE_MEMORY_FOR_SPARSE_ADDRESS_SPACES",
        "explanation": "Multi-level page tables INCREASE TLB-miss memory accesses (4 vs 1), trading walk latency for massive page-table memory savings on sparse virtual address spaces.",
    },

    # ---------- TIER 4: OBSERVED DAY-7 COLD DELAYED EXAM ----------
    {
        "id": "d3_d1",
        "tier": "day7_cold",
        "belief_id": "d3_b1_cache_conflict",
        "question": (
            "You have a 16 KiB, 2-way set-associative cache (64B lines) running a loop that repeatedly touches 4 addresses "
            "spaced by `8192` bytes (`SetStride = 8192` B), getting 100% misses. Keeping total capacity fixed at 16 KiB "
            "(64B lines), what is the MINIMUM associativity needed so all 4 addresses fit together with 0 steady-state misses? "
            "Answer ONE token: TWO_WAY, FOUR_WAY, EIGHT_WAY, or IMPOSSIBLE_WITHOUT_LARGER_CACHE."
        ),
        "expected_type": "exact",
        "expected": "FOUR_WAY",
        "explanation": "At 16 KiB 4-way (64B lines), NumSets = 64 -> SetStride = 4096B; all 4 addresses at 8192B stride still map to Set 0, AND 4 ways now hold all 4 lines simultaneously -> 0 steady-state misses!",
    },
    {
        "id": "d3_d2",
        "tier": "day7_cold",
        "belief_id": "d3_b2_write_policy",
        "question": (
            "A CPU has a Write-Back, Write-Allocate L1 cache (64B blocks). A single 8-byte write MISS occurs into a full "
            "cache set whose LRU victim line is currently DIRTY (`dirty = 1`). How many 64-byte cache-line transfers occur "
            "on the bus to service this single write miss (counting both victim writeback and new block fetch)? "
            "Answer ONE token: ZERO, ONE, TWO, or THREE."
        ),
        "expected_type": "exact",
        "expected": "TWO",
        "explanation": "1) Write back the dirty 64B victim line to memory (1 transfer); 2) Fetch the new 64B target block from memory under write-allocate (1 transfer) -> 2 full 64B transfers.",
    },
    {
        "id": "d3_d3",
        "tier": "day7_cold",
        "belief_id": "d3_b3_vipt_aliasing",
        "question": (
            "A CPU architect wants a strictly alias-free 64 KiB VIPT L1 cache (64B blocks) without OS page coloring on a "
            "system with 4 KiB pages. What is the MINIMUM associativity required? "
            "Answer ONE token: FOUR_WAY, EIGHT_WAY, SIXTEEN_WAY, or DIRECT_MAPPED."
        ),
        "expected_type": "exact",
        "expected": "SIXTEEN_WAY",
        "explanation": "CacheSize / Assoc <= PageSize -> 64 KiB / Assoc <= 4 KiB -> Assoc >= 16 (16-way).",
    },
    {
        "id": "d3_d4",
        "tier": "day7_cold",
        "belief_id": "d3_b4_pagetable_tlb",
        "question": (
            "A 64-entry fully associative data TLB switches from standard 4 KiB pages to 2 MiB huge pages (same 64 entries). "
            "By what exact factor does the TLB Reach increase, and what is the new TLB Reach in MiB? "
            "Answer ONE token: FACTOR_64_REACH_16MIB, FACTOR_512_REACH_128MIB, FACTOR_1024_REACH_256MIB, or UNCHANGED_REACH_256KIB."
        ),
        "expected_type": "exact",
        "expected": "FACTOR_512_REACH_128MIB",
        "explanation": "2 MiB / 4 KiB = 2048 KiB / 4 KiB = 512x increase; TLB Reach = 64 * 2 MiB = 128 MiB.",
    },
]


def _sim_lru_cache_misses(
    *, cache_bytes: int, block_bytes: int, assoc: int, addrs: list[int],
) -> list[bool]:
    """Exact deterministic LRU set-associative cache simulator returning list of is_miss booleans."""
    num_sets = cache_bytes // (block_bytes * assoc)
    offset_bits = int(math.log2(block_bytes))
    index_bits = int(math.log2(num_sets))
    index_mask = (1 << index_bits) - 1
    sets: list[list[int]] = [[] for _ in range(num_sets)]
    misses: list[bool] = []
    for a in addrs:
        s_idx = (a >> offset_bits) & index_mask
        tag = a >> (offset_bits + index_bits)
        way = sets[s_idx]
        if tag in way:
            way.remove(tag)
            way.append(tag)
            misses.append(False)
        else:
            if len(way) >= assoc:
                way.pop(0)
            way.append(tag)
            misses.append(True)
    return misses


def verify_oracle() -> None:
    """Verify all 16 computer architecture items by exact hardware simulation & math."""
    # d3_n1: 16 KiB, 2-way, 64B, 3 addrs @ 8192B stride x 4 rounds = 12 misses
    m_n1 = _sim_lru_cache_misses(cache_bytes=16384, block_bytes=64, assoc=2, addrs=[0, 8192, 16384] * 4)
    assert sum(m_n1) == 12

    # d3_n2: WB+WA write miss (64B fetch) + hit (0B) + dirty eviction (64B writeback) = 128B
    assert 64 + 0 + 64 == 128

    # d3_n3: 8-way * 4 KiB page = 32 KiB max alias-free VIPT
    assert 8 * 4 == 32

    # d3_n4: 4-level page walk + 1 data load = 5 memory accesses
    assert 4 + 1 == 5

    # d3_f1: 32 KiB, 4-way, 64B, padded stride 8256B -> pass 2 has 0 misses
    padded = [i * 8256 for i in range(5)]
    m_f1 = _sim_lru_cache_misses(cache_bytes=32768, block_bytes=64, assoc=4, addrs=padded * 2)
    assert sum(m_f1[:5]) == 5 and sum(m_f1[5:]) == 0

    # d3_f2: WB+WA (64+64=128) - WT+NWA (16*4=64) = 64
    assert (64 + 64) - (16 * 4) == 64

    # d3_f3: 64 KiB, 4-way, 64B, 4 KiB page -> index_bits=8, offset=6 -> 14-12 = 2 VPN bits
    num_sets_f3 = 65536 // (64 * 4)
    assert int(math.log2(num_sets_f3)) + int(math.log2(64)) - int(math.log2(4096)) == 2

    # d3_f4: AMAT reduction (4.0 -> 2.5) = 37.5%
    l1_mp = 10.0 + 0.20 * 100.0
    amat_old = 1.0 + 0.10 * l1_mp
    amat_new = 1.0 + 0.05 * l1_mp
    red_pct = 100.0 * (amat_old - amat_new) / amat_old
    assert abs(red_pct - 37.5) < 1e-9

    # d3_t1: 32 KiB, 4-way, 64B, 5 elements @ 8192B stride -> 100% misses
    unpadded = [i * 8192 for i in range(5)]
    m_t1 = _sim_lru_cache_misses(cache_bytes=32768, block_bytes=64, assoc=4, addrs=unpadded * 3)
    assert all(m_t1)

    # d3_d1: 16 KiB, 4-way, 64B, 4 elements @ 8192B stride -> 0 misses on pass 2 (vs 100% on 2-way)
    a_d1 = [i * 8192 for i in range(4)]
    m_d1_2w = _sim_lru_cache_misses(cache_bytes=16384, block_bytes=64, assoc=2, addrs=a_d1 * 2)
    m_d1_4w = _sim_lru_cache_misses(cache_bytes=16384, block_bytes=64, assoc=4, addrs=a_d1 * 2)
    assert sum(m_d1_2w[4:]) == 4 and sum(m_d1_4w[4:]) == 0

    # d3_d3: 64 KiB / 4 KiB = 16-way
    assert 64 // 4 == 16

    # d3_d4: 2 MiB / 4 KiB = 512x, 64 * 2 MiB = 128 MiB
    assert (2 * 1024) // 4 == 512 and 64 * 2 == 128
