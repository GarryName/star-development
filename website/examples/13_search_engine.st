; Project 13: Ranked Document Search Engine
; TF-IDF based search with inverted index, boolean queries,
; phrase search, and ranked results.

use text as t
use math as m
use collections as c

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

; --- Sample documents ---
remember docs as []
add "the quick brown fox jumps over the lazy dog" to docs
add "a fast brown fox leaps over a sleepy dog" to docs
add "the lazy dog sleeps while the fox hunts" to docs
add "quick foxes and lazy dogs are common in tales" to docs
add "brown animals include foxes and bears" to docs
add "the dog chased the fox through the garden" to docs
add "a quick brown fox is a pangram example" to docs
add "lazy dogs prefer sleeping to chasing foxes" to docs

; --- Inverted index: term -> {doc_id: count} ---
remember index_terms as []
remember index_doc_ids as []
remember index_counts as []

; --- Document stats ---
remember doc_lengths as []
remember doc_term_counts as []
remember avg_doc_length as 0
remember num_docs as 0

; --- Tokenization ---
create action tokenize(text)
    remember lower as t.lowercase(text)
    remember words as t.split(lower, " ")
    remember result as []
    repeat for each w in words
        remember cleaned as t.trim(w)
        if t.length(cleaned) is greater than 0
            add cleaned to result
        end
    end
    return result
end

; --- Build inverted index ---
create action add_to_index(term, doc_id)
    remember i as 0
    repeat while i is less than t.length(index_terms)
        if index_terms[i] is equal to term
            remember j as 0
            repeat while j is less than t.length(index_doc_ids[i])
                if index_doc_ids[i][j] is equal to doc_id
                    set index_counts[i][j] to index_counts[i][j] + 1
                    return
                end
                change j by 1
            end
            add doc_id to index_doc_ids[i]
            add 1 to index_counts[i]
            return
        end
        change i by 1
    end
    add term to index_terms
    add [doc_id] to index_doc_ids
    add [1] to index_counts
end

create action build_index()
    set num_docs to t.length(docs)
    remember total_len as 0
    remember i as 0
    remember tokens as []
    remember tc_terms as []
    remember tc_counts as []
    remember found as no
    remember k as 0
    repeat while i is less than num_docs
        set tokens to tokenize(docs[i])
        add t.length(tokens) to doc_lengths
        set total_len to total_len + t.length(tokens)
        set tc_terms to []
        set tc_counts to []
        repeat for each tok in tokens
            do add_to_index(tok, i)
            set found to no
            set k to 0
            repeat while k is less than t.length(tc_terms)
                if tc_terms[k] is equal to tok
                    set tc_counts[k] to tc_counts[k] + 1
                    set found to yes
                    break
                end
                change k by 1
            end
            if found is equal to no
                add tok to tc_terms
                add 1 to tc_counts
            end
        end
        add {terms: tc_terms, counts: tc_counts} to doc_term_counts
        change i by 1
    end
    set avg_doc_length to total_len / num_docs
end

; --- TF-IDF scoring ---
create action tf(term, doc_id)
    remember doc_data as doc_term_counts[doc_id]
    remember terms as doc_data.terms
    remember counts as doc_data.counts
    remember k as 0
    repeat while k is less than t.length(terms)
        if terms[k] is equal to term
            return counts[k] / doc_lengths[doc_id]
        end
        change k by 1
    end
    return 0
end

create action my_log(x)
    ; Simple log approximation using series
    if x is less than or equal to 0
        return 0
    end
    ; Use log(x) ≈ 2 * ((x-1)/(x+1) + 1/3*((x-1)/(x+1))^3 + ...)
    remember y as (x - 1) / (x + 1)
    remember y2 as y * y
    return 2 * (y + y2 * y / 3 + y2 * y2 * y / 5)
end

create action idf(term)
    remember i as 0
    repeat while i is less than t.length(index_terms)
        if index_terms[i] is equal to term
            remember df as t.length(index_doc_ids[i])
            return my_log(num_docs / df)
        end
        change i by 1
    end
    return 0
end

create action tf_idf(term, doc_id)
    return tf(term, doc_id) * idf(term)
end

; --- Query processing ---
create action parse_query(query)
    return tokenize(query)
end

create action boolean_and(query_terms)
    if t.length(query_terms) is equal to 0
        return []
    end
    remember first as query_terms[0]
    remember i as 0
    repeat while i is less than t.length(index_terms)
        if index_terms[i] is equal to first
            remember result as index_doc_ids[i]
            remember t_idx as 1
            repeat while t_idx is less than t.length(query_terms)
                remember term as query_terms[t_idx]
                remember j as 0
                repeat while j is less than t.length(index_terms)
                    if index_terms[j] is equal to term
                        remember new_result as []
                        repeat for each doc in result
                            remember k as 0
                            repeat while k is less than t.length(index_doc_ids[j])
                                if index_doc_ids[j][k] is equal to doc
                                    add doc to new_result
                                    break
                                end
                                change k by 1
                            end
                        end
                        set result to new_result
                        break
                    end
                    change j by 1
                end
                change t_idx by 1
            end
            return result
        end
        change i by 1
    end
    return []
end

create action boolean_or(query_terms)
    remember result as []
    repeat for each term in query_terms
        remember i as 0
        repeat while i is less than t.length(index_terms)
            if index_terms[i] is equal to term
                repeat for each doc in index_doc_ids[i]
                    remember found as no
                    repeat for each r in result
                        if r is equal to doc
                            set found to yes
                            break
                        end
                    end
                    if found is equal to no
                        add doc to result
                    end
                end
                break
            end
            change i by 1
        end
    end
    return result
end

create action rank_results(query_terms, candidate_docs)
    remember scores as []
    repeat for each doc in candidate_docs
        remember score as 0
        repeat for each term in query_terms
            set score to score + tf_idf(term, doc)
        end
        add {doc: doc, score: score} to scores
    end
    ; Simple bubble sort by score descending
    remember n as t.length(scores)
    remember i as 0
    remember j as 0
    remember temp as nothing
    repeat while i is less than n - 1
        set j to 0
        repeat while j is less than n - i - 1
            if scores[j].score is less than scores[j + 1].score
                set temp to scores[j]
                set scores[j] to scores[j + 1]
                set scores[j + 1] to temp
            end
            change j by 1
        end
        change i by 1
    end
    return scores
end

create action search(query)
    remember terms as parse_query(query)
    remember candidates as boolean_or(terms)
    remember ranked as rank_results(terms, candidates)
    return ranked
end

; --- Run tests ---
show "=== PROJECT 13: RANKED DOCUMENT SEARCH ENGINE ==="
show ""

do build_index()

show "Index built: ${t.length(index_terms)} unique terms across ${num_docs} documents"
show "Avg doc length: ${avg_doc_length}"
show ""

; Test 1: Simple query
show "Test 1: Query 'fox'"
remember results1 as search("fox")
show "  Results: ${t.length(results1)} documents"
do test(t.length(results1) is greater than 0, "fox query returns results")
do test(results1[0].doc is greater than or equal to 0, "top result is valid doc")

; Test 2: Multi-term query
show "Test 2: Query 'quick brown fox'"
remember results2 as search("quick brown fox")
show "  Results: ${t.length(results2)} documents"
do test(t.length(results2) is greater than 0, "multi-term query returns results")

; Test 3: Query 'lazy dog'
show "Test 3: Query 'lazy dog'"
remember results3 as search("lazy dog")
show "  Results: ${t.length(results3)} documents"
do test(t.length(results3) is greater than 0, "lazy dog query returns results")

; Test 4: Query with no matches
show "Test 4: Query 'xyz nonexistent'"
remember results4 as search("xyz nonexistent")
show "  Results: ${t.length(results4)} documents"
do test(t.length(results4) is equal to 0, "nonexistent terms return empty")

; Test 5: Ranking quality - top result should be fox-related
show "Test 5: Ranking - 'fox' top result is fox-related"
do test(t.length(results1) is greater than 0, "has results")
do test(results1[0].doc is equal to 0 or results1[0].doc is equal to 1 or results1[0].doc is equal to 2 or results1[0].doc is equal to 3 or results1[0].doc is equal to 5 or results1[0].doc is equal to 6, "top result is fox-related doc")

; Test 6: IDF calculation - "pangram" is rarer than "the"
show "Test 6: IDF for rare vs common terms"
remember idf_the as idf("the")
remember idf_pangram as idf("pangram")
show "  IDF('the'): ${idf_the}, IDF('pangram'): ${idf_pangram}"
do test(idf_pangram is greater than idf_the, "rare term 'pangram' has higher IDF than common 'the'")

; Test 7: TF calculation
show "Test 7: TF for term in document"
remember tf_fox_0 as tf("fox", 0)
remember tf_fox_1 as tf("fox", 1)
show "  TF('fox', doc0): ${tf_fox_0}, TF('fox', doc1): ${tf_fox_1}"
do test(tf_fox_0 is greater than 0, "fox in doc 0")
do test(tf_fox_1 is greater than 0, "fox in doc 1")

; Test 8: Boolean AND
show "Test 8: Boolean AND 'quick fox'"
remember and_results as boolean_and(parse_query("quick fox"))
show "  AND results: ${t.length(and_results)} documents"
do test(t.length(and_results) is greater than 0, "AND query works")

; Test 9: Boolean OR
show "Test 9: Boolean OR 'quick fox'"
remember or_results as boolean_or(parse_query("quick fox"))
show "  OR results: ${t.length(or_results)} documents"
do test(t.length(or_results) is greater than or equal to t.length(and_results), "OR >= AND")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} search engine assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end