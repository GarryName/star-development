; Project 14: Cryptographic Hash Chain
; Merkle trees, hash chains, proof-of-work, and
; blockchain-style data structures with verification.

use math as m
use text as t
use random as r

; --- Test harness ---
remember tests_run as 0
remember failures as []

create action test(condition, message)
    change tests_run by 1
    if condition is equal to no
        add message to failures
        show "FAIL: ${message}"
    end
end

; --- Simple hash function (length-based) ---
create action hash32(data)
    remember h as 5381
    remember len as t.length(data)
    set h to (h * 33) + len
    set h to h % 4294967296
    ; Use word count and word lengths for content sensitivity
    remember words as t.split(data, " ")
    remember word_count as t.length(words)
    set h to (h * 33) + word_count
    set h to h % 4294967296
    if word_count is greater than 0
        remember first_word as words[0]
        remember fw_len as t.length(first_word)
        set h to (h * 33) + fw_len
        set h to h % 4294967296
    end
    if word_count is greater than 1
        remember second_word as words[1]
        remember sw_len as t.length(second_word)
        set h to (h * 33) + sw_len
        set h to h % 4294967296
    end
    if word_count is greater than 2
        remember third_word as words[2]
        remember tw_len as t.length(third_word)
        set h to (h * 33) + tw_len
        set h to h % 4294967296
    end
    ; Add sum of word lengths for more sensitivity
    remember sum_wl as 0
    remember wi as 0
    repeat while wi is less than word_count
        set sum_wl to sum_wl + t.length(words[wi])
        change wi by 1
    end
    set h to (h * 33) + sum_wl
    set h to h % 4294967296
    return h
end

create action pow2(exp)
    remember result as 1
    remember i as 0
    repeat while i is less than exp
        set result to result * 2
        change i by 1
    end
    return result
end

create action hash_combine(a, b)
    return hash32("${a}${b}")
end

; --- Hash Chain ---
remember chain_blocks as []
remember chain_hashes as []

create action chain_add(data)
    remember prev_hash as 0
    if t.length(chain_hashes) is greater than 0
        set prev_hash to chain_hashes[t.length(chain_hashes) - 1]
    end
    remember block as {data: data, prev: prev_hash}
    add block to chain_blocks
    remember h as hash_combine(prev_hash, data)
    add h to chain_hashes
    return h
end

create action chain_verify()
    if t.length(chain_blocks) is equal to 0
        return yes
    end
    remember i as 0
    remember block as nothing
    remember expected_prev as 0
    remember computed as 0
    repeat while i is less than t.length(chain_blocks)
        set block to chain_blocks[i]
        set expected_prev to 0
        if i is greater than 0
            set expected_prev to chain_hashes[i - 1]
        end
        if block.prev is not equal to expected_prev
            return no
        end
        set computed to hash_combine(block.prev, block.data)
        if computed is not equal to chain_hashes[i]
            return no
        end
        change i by 1
    end
    return yes
end

; --- Merkle Tree ---
remember mt_leaves as []
remember mt_levels as []

create action mt_add_leaf(data)
    remember h as hash32(data)
    add h to mt_leaves
end

create action mt_build()
    set mt_levels to [mt_leaves]
    remember current as mt_leaves
    remember next_level as []
    remember i as 0
    remember left as 0
    remember right as 0
    repeat while t.length(current) is greater than 1
        set next_level to []
        set i to 0
        repeat while i is less than t.length(current)
            set left to current[i]
            set right to left
            if i + 1 is less than t.length(current)
                set right to current[i + 1]
            end
            add hash_combine(left, right) to next_level
            change i by 2
        end
        add next_level to mt_levels
        set current to next_level
    end
end

create action mt_root()
    if t.length(mt_levels) is equal to 0
        return 0
    end
    remember top as mt_levels[t.length(mt_levels) - 1]
    return top[0]
end

create action mt_prove(index)
    if index is greater than or equal to t.length(mt_leaves)
        return nothing
    end
    remember proof as []
    remember idx as index
    remember level as 0
    remember current_level as []
    remember sibling_idx as 0
    remember temp_idx as 0
    remember div_result as 0
    repeat while level is less than t.length(mt_levels) - 1
        set current_level to mt_levels[level]
        set sibling_idx to idx
        if idx % 2 is equal to 0
            if idx + 1 is less than t.length(current_level)
                set sibling_idx to idx + 1
            otherwise
                set sibling_idx to idx
            end
        otherwise
            set sibling_idx to idx - 1
        end
        add current_level[sibling_idx] to proof
        ; Integer division by 2 using loop
        set temp_idx to idx
        set div_result to 0
        repeat while temp_idx is greater than or equal to 2
            set temp_idx to temp_idx - 2
            change div_result by 1
        end
        set idx to div_result
        change level by 1
    end
    return proof
end

create action mt_verify(leaf, proof, root)
    remember current as leaf
    remember i as 0
    repeat while i is less than t.length(proof)
        set current to hash_combine(current, proof[i])
        change i by 1
    end
    return current is equal to root
end

; --- Proof of Work ---
create action pow_hash(data, nonce)
    return hash32("${data} ${nonce}")
end

create action pow_mine(data, difficulty)
    remember nonce as 0
    remember target as 4294967296 / pow2(difficulty)
    remember h as 0
    repeat while nonce is less than 100
        set h to pow_hash(data, nonce)
        if h is less than target
            return {nonce: nonce, hash: h}
        end
        change nonce by 1
    end
    return nothing
end

create action pow_verify(data, nonce, difficulty)
    remember target as 4294967296 / pow2(difficulty)
    remember h as pow_hash(data, nonce)
    return h is less than target
end

; --- Blockchain Block ---
remember bc_blocks as []
remember bc_difficulty as 1

create action bc_genesis()
    remember genesis as {index: 0, timestamp: 0, data: "genesis", prev_hash: 0, nonce: 0, hash: 0}
    set genesis.hash to hash32("00genesis00")
    add genesis to bc_blocks
end

create action bc_add_block(data)
    remember prev as bc_blocks[t.length(bc_blocks) - 1]
    remember index as prev.index + 1
    remember timestamp as index
    remember nonce as 0
    remember target as 4294967296 / pow2(bc_difficulty)
    remember h as 0
    repeat while yes
        set h to hash32("${index}${timestamp}${data}${prev.hash}${nonce}")
        if h is less than target
            remember block as {index: index, timestamp: timestamp, data: data, prev_hash: prev.hash, nonce: nonce, hash: h}
            add block to bc_blocks
            return block
        end
        change nonce by 1
        if nonce is greater than 5000
            return nothing
        end
    end
end

create action bc_verify()
    if t.length(bc_blocks) is equal to 0
        return no
    end
    remember i as 0
    remember block as nothing
    remember prev as nothing
    remember computed as 0
    remember target as 0
    repeat while i is less than t.length(bc_blocks)
        set block to bc_blocks[i]
        if i is equal to 0
            if block.prev_hash is not equal to 0
                return no
            end
        otherwise
            set prev to bc_blocks[i - 1]
            if block.prev_hash is not equal to prev.hash
                return no
            end
        end
        set computed to hash32("${block.index}${block.timestamp}${block.data}${block.prev_hash}${block.nonce}")
        if computed is not equal to block.hash
            return no
        end
        set target to 4294967296 / pow2(bc_difficulty)
        if block.hash is greater than or equal to target
            return no
        end
        change i by 1
    end
    return yes
end

; --- Run Tests ---
show "=== PROJECT 14: CRYPTOGRAPHIC HASH CHAIN ==="
show ""

; Test 1: Hash function determinism
show "Test 1: Hash determinism"
remember h1 as hash32("hello")
remember h2 as hash32("hello")
show "  hash('hello') = ${h1}"
do test(h1 is equal to h2, "same input gives same hash")
do test(h1 is not equal to hash32("hello world"), "different input gives different hash")

; Test 2: Hash chain
show "Test 2: Hash chain add and verify"
do chain_add("block1")
do chain_add("block2")
do chain_add("block3")
show "  Chain length: ${t.length(chain_blocks)}"
do test(chain_verify() is equal to yes, "valid chain verifies")
; Test tamper detection with fresh chain
do chain_add("tamper_test1")
do chain_add("tamper_test2")
set chain_blocks[t.length(chain_blocks) - 2].data to "tampered"
do test(chain_verify() is equal to no, "tampered chain fails")

; Test 3: Merkle tree
show "Test 3: Merkle tree build and proof"
do mt_add_leaf("tx1")
do mt_add_leaf("tx2")
do mt_add_leaf("tx3")
do mt_add_leaf("tx4")
do mt_build()
remember root as mt_root()
show "  Merkle root: ${root}"
remember proof as mt_prove(2)
show "  Proof for leaf 2: ${t.length(proof)} siblings"
do test(mt_verify(hash32("tx3"), proof, root) is equal to yes, "valid proof verifies")

; Test 4: Proof of Work
show "Test 4: Proof of Work mining"
remember pow_result as pow_mine("test data", 2)
show "  Mined nonce: ${pow_result}, hash: ${pow_result}"
do test(pow_result is not equal to nothing, "mining succeeds")

; Test 5: Blockchain
show "Test 5: Blockchain add and verify"
do bc_genesis()
do bc_add_block("block 1 data")
do bc_add_block("block 2 data")
do bc_add_block("block 3 data")
show "  Blockchain height: ${t.length(bc_blocks)}"
do test(bc_verify() is equal to yes, "valid blockchain verifies")
; Tamper
set bc_blocks[1].data to "tampered"
do test(bc_verify() is equal to no, "tampered blockchain fails")

; Test 6: Hash chain length
show "Test 6: Hash chain integrity"
; Create fresh chain for this test by resetting
remember saved_blocks as chain_blocks
remember saved_hashes as chain_hashes
set chain_blocks to []
set chain_hashes to []
do chain_add("integrity_test_0")
do chain_add("integrity_test_1")
do chain_add("integrity_test_2")
remember orig_len as t.length(chain_blocks)
do chain_add("block4")
do chain_add("block5")
do test(t.length(chain_blocks) is equal to orig_len + 2, "chain grows correctly")
do test(chain_verify() is equal to yes, "extended chain verifies")
; Restore original chains
set chain_blocks to saved_blocks
set chain_hashes to saved_hashes

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} hash chain assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end