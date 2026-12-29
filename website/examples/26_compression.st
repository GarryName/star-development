; Project 26: Text Compression Toolkit
; LZ77 sliding-window tokens plus Huffman prefix coding, frequency analysis,
; and round-trip tests (including overlapping LZ77 copies).

use text as t

; --- Test harness ---
remember tests_run as 0
remember failures as []

create action check(condition, message)
    change tests_run by 1
    if condition is equal to no
        add message to failures
        show "FAIL: ${message}"
    end
end

; --- LZ77 compression ---
; Tokens have {offset, length, next_char}; empty next_char marks end-of-input.
create action lz77_encode(input, window_size, lookahead_size)
    remember tokens as []
    remember position as 0
    remember window_start as 0
    remember candidate as 0
    remember match_length as 0
    remember best_length as 0
    remember best_offset as 0
    remember compare_index as 0
    remember next_position as 0
    remember next_char as ""
    remember input_length as t.length(input)
    repeat while position is less than input_length
        set window_start to position - window_size
        if window_start is less than 0
            set window_start to 0
        end
        set candidate to window_start
        set best_length to 0
        set best_offset to 0
        repeat while candidate is less than position
            set match_length to 0
            repeat while match_length is less than lookahead_size and position + match_length is less than input_length and t.at(input, candidate + match_length) is equal to t.at(input, position + match_length)
                change match_length by 1
            end
            if match_length is greater than best_length
                set best_length to match_length
                set best_offset to position - candidate
            end
            change candidate by 1
        end
        set next_position to position + best_length
        set next_char to ""
        if next_position is less than input_length
            set next_char to t.at(input, next_position)
        end
        add {offset: best_offset, length: best_length, next_char: next_char} to tokens
        if next_char is equal to ""
            set position to input_length
        otherwise
            set position to next_position + 1
        end
    end
    return tokens
end

create action lz77_decode(tokens)
    remember output as ""
    remember token_index as 0
    remember token as nothing
    remember copy_index as 0
    remember source_index as 0
    repeat while token_index is less than t.length(tokens)
        set token to tokens[token_index]
        set copy_index to 0
        repeat while copy_index is less than token.length
            set source_index to t.length(output) - token.offset
            set output to output + t.at(output, source_index)
            change copy_index by 1
        end
        if token.next_char is not equal to ""
            set output to output + token.next_char
        end
        change token_index by 1
    end
    return output
end

create action lz77_token_count(tokens)
    return t.length(tokens)
end

; --- Huffman frequency table ---
create action huffman_frequencies(input)
    remember symbols as []
    remember counts as []
    remember input_index as 0
    remember symbol_index as 0
    remember search_index as 0
    remember found_index as -1
    remember symbol as ""
    repeat while input_index is less than t.length(input)
        set symbol to t.at(input, input_index)
        set found_index to -1
        set search_index to 0
        repeat while search_index is less than t.length(symbols)
            if symbols[search_index] is equal to symbol
                set found_index to search_index
            end
            change search_index by 1
        end
        if found_index is equal to -1
            add symbol to symbols
            add 1 to counts
        otherwise
            set counts[found_index] to counts[found_index] + 1
        end
        change input_index by 1
    end
    return {symbols: symbols, counts: counts}
end

; --- Huffman tree priority queue helpers ---
create action huffman_leaf(symbol, frequency)
    return {symbol: symbol, frequency: frequency, left: nothing, right: nothing}
end

create action huffman_parent(left_node, right_node)
    return {symbol: "", frequency: left_node.frequency + right_node.frequency, left: left_node, right: right_node}
end

create action remove_at(values, index)
    remember cursor as index
    remember final_index as t.length(values) - 1
    repeat while cursor is less than final_index
        set values[cursor] to values[cursor + 1]
        change cursor by 1
    end
    remove values[t.length(values) - 1] from values
end

create action extract_min(nodes)
    if t.length(nodes) is equal to 0
        return nothing
    end
    remember minimum_index as 0
    remember index as 1
    repeat while index is less than t.length(nodes)
        if nodes[index].frequency is less than nodes[minimum_index].frequency
            set minimum_index to index
        end
        change index by 1
    end
    remember result as nodes[minimum_index]
    do remove_at(nodes, minimum_index)
    return result
end

create action build_huffman_tree(frequency_table)
    remember nodes as []
    remember index as 0
    remember left_node as nothing
    remember right_node as nothing
    repeat while index is less than t.length(frequency_table.symbols)
        add huffman_leaf(frequency_table.symbols[index], frequency_table.counts[index]) to nodes
        change index by 1
    end
    if t.length(nodes) is equal to 0
        return nothing
    end
    repeat while t.length(nodes) is greater than 1
        set left_node to extract_min(nodes)
        set right_node to extract_min(nodes)
        add huffman_parent(left_node, right_node) to nodes
    end
    return nodes[0]
end

create action huffman_collect_codes(node, prefix, symbols, codes)
    if node.left is equal to nothing and node.right is equal to nothing
        if prefix is equal to ""
            add node.symbol to symbols
            add "0" to codes
        otherwise
            add node.symbol to symbols
            add prefix to codes
        end
        return nothing
    end
    do huffman_collect_codes(node.left, prefix + "0", symbols, codes)
    do huffman_collect_codes(node.right, prefix + "1", symbols, codes)
end

create action huffman_codes(root)
    remember symbols as []
    remember codes as []
    if root is not equal to nothing
        do huffman_collect_codes(root, "", symbols, codes)
    end
    return {symbols: symbols, codes: codes}
end

create action huffman_code_for(symbol, code_table)
    remember index as 0
    repeat while index is less than t.length(code_table.symbols)
        if code_table.symbols[index] is equal to symbol
            return code_table.codes[index]
        end
        change index by 1
    end
    return ""
end

create action huffman_encode(input, code_table)
    remember bits as ""
    remember index as 0
    repeat while index is less than t.length(input)
        set bits to bits + huffman_code_for(t.at(input, index), code_table)
        change index by 1
    end
    return bits
end

create action huffman_decode(bits, root)
    remember output as ""
    if root is equal to nothing
        return output
    end
    if root.left is equal to nothing and root.right is equal to nothing
        remember index as 0
        repeat while index is less than t.length(bits)
            set output to output + root.symbol
            change index by 1
        end
        return output
    end
    remember current as root
    remember bit_index as 0
    remember bit as ""
    repeat while bit_index is less than t.length(bits)
        set bit to t.at(bits, bit_index)
        if bit is equal to "0"
            set current to current.left
        otherwise
            set current to current.right
        end
        if current.left is equal to nothing and current.right is equal to nothing
            set output to output + current.symbol
            set current to root
        end
        change bit_index by 1
    end
    return output
end

; --- Tests ---
show "=== PROJECT 26: TEXT COMPRESSION TOOLKIT ==="

; Test 1: Frequency counting
show "Test 1: Huffman frequency table"
remember frequencies as huffman_frequencies("banana")
do check(t.length(frequencies.symbols) is equal to 3, "three unique symbols")
do check(frequencies.counts[0] is equal to 1, "first symbol frequency")
do check(frequencies.counts[1] is equal to 3, "second symbol frequency")
do check(frequencies.counts[2] is equal to 2, "third symbol frequency")

; Test 2: LZ77 literal-only input
show "Test 2: LZ77 literal encoding"
remember literal_tokens as lz77_encode("abcd", 8, 4)
remember literal_roundtrip as lz77_decode(literal_tokens)
do check(literal_roundtrip is equal to "abcd", "literal sequence round-trips")
do check(t.length(literal_tokens) is equal to 4, "distinct literals use one token each")

; Test 3: LZ77 repeated data and back-references
show "Test 3: LZ77 repeated sequence"
remember repeated as "abcabcabcabcabcabc"
remember repeated_tokens as lz77_encode(repeated, 12, 8)
remember repeated_copy as lz77_decode(repeated_tokens)
do check(repeated_copy is equal to repeated, "overlapping back-reference round-trips")
do check(t.length(repeated_tokens) is less than t.length(repeated), "repetition reduces token count")

; Test 4: LZ77 edge cases
show "Test 4: LZ77 edge cases"
remember empty_tokens as lz77_encode("", 8, 4)
do check(t.length(empty_tokens) is equal to 0, "empty input has no tokens")
do check(lz77_decode(empty_tokens) is equal to "", "empty stream decodes")
remember one_char_tokens as lz77_encode("z", 8, 4)
do check(lz77_decode(one_char_tokens) is equal to "z", "single character round-trips")

; Test 5: Huffman tree and prefix codes
show "Test 5: Huffman code generation"
remember banana_root as build_huffman_tree(frequencies)
remember banana_codes as huffman_codes(banana_root)
do check(t.length(banana_codes.symbols) is equal to 3, "code for each unique symbol")
do check(t.length(huffman_code_for("a", banana_codes)) is less than t.length(huffman_code_for("b", banana_codes)), "more frequent symbol gets shorter code")
remember encoded_banana as huffman_encode("banana", banana_codes)
remember decoded_banana as huffman_decode(encoded_banana, banana_root)
do check(decoded_banana is equal to "banana", "Huffman stream round-trips")
do check(t.length(encoded_banana) is less than t.length("banana") * 8, "Huffman bits beat eight-bit baseline")

; Test 6: Huffman all-equal and singleton inputs
show "Test 6: Huffman edge cases"
remember equal_text as "abcd"
remember equal_freqs as huffman_frequencies(equal_text)
remember equal_root as build_huffman_tree(equal_freqs)
remember equal_codes as huffman_codes(equal_root)
do check(huffman_decode(huffman_encode(equal_text, equal_codes), equal_root) is equal to equal_text, "equal-frequency symbols round-trip")
remember singleton as "zzzzzz"
remember singleton_freqs as huffman_frequencies(singleton)
remember singleton_root as build_huffman_tree(singleton_freqs)
remember singleton_codes as huffman_codes(singleton_root)
do check(huffman_encode(singleton, singleton_codes) is equal to "000000", "singleton uses zero code")
do check(huffman_decode("000000", singleton_root) is equal to singleton, "singleton stream decodes")
remember empty_root as build_huffman_tree(huffman_frequencies(""))
do check(empty_root is equal to nothing, "empty input has no Huffman tree")
do check(huffman_decode("", empty_root) is equal to "", "empty Huffman stream decodes")

; Test 7: Mixed round-trip stress
show "Test 7: Mixed compression round-trip"
remember sample as "the quick brown fox jumps over the lazy dog; the fox is quick"
remember sample_tokens as lz77_encode(sample, 16, 10)
remember sample_copy as lz77_decode(sample_tokens)
remember sample_freqs as huffman_frequencies(sample)
remember sample_root as build_huffman_tree(sample_freqs)
remember sample_table as huffman_codes(sample_root)
remember sample_bits as huffman_encode(sample, sample_table)
remember sample_decoded as huffman_decode(sample_bits, sample_root)
do check(sample_copy is equal to sample, "LZ77 mixed text round-trip")
do check(sample_decoded is equal to sample, "Huffman mixed text round-trip")
do check(t.length(sample_tokens) is less than t.length(sample), "mixed text LZ77 compression")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} compression assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end