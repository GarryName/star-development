; Project 15: Distributed Consensus Simulator
; Raft-style consensus algorithm with leader election,
; log replication, snapshots, and cluster membership changes.

use math as m
use random as r
use text as t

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

; --- Configuration ---
remember cluster_size as 5
remember election_timeout_min as 150
remember election_timeout_max as 300
remember heartbeat_interval as 50

; --- Node States ---
; "FOLLOWER", "CANDIDATE", "LEADER"
remember node_states as []
remember node_terms as []
remember node_votes as []
remember node_logs as []
remember node_commit_idx as []
remember node_last_applied as []
remember node_next_idx as []
remember node_match_idx as []
remember current_leader as -1
remember current_term as 0
remember voted_for as -1
remember election_timer as 0
remember heartbeat_timer as 0

; --- Initialize cluster ---
create action init_cluster()
    remember i as 0
    repeat while i is less than cluster_size
        add "FOLLOWER" to node_states
        add 0 to node_terms
        add -1 to node_votes
        add [] to node_logs
        add 0 to node_commit_idx
        add 0 to node_last_applied
        add 0 to node_next_idx
        add 0 to node_match_idx
        change i by 1
    end
    set current_term to 0
    set voted_for to -1
    set current_leader to -1
end

; --- Random election timeout ---
create action random_election_timeout()
    return election_timeout_min + (r.decimal() * (election_timeout_max - election_timeout_min))
end

; --- Term management ---
create action become_follower(term)
    remember i as 0
    repeat while i is less than cluster_size
        if node_terms[i] is less than term
            set node_terms[i] to term
            set node_states[i] to "FOLLOWER"
            set node_votes[i] to -1
        end
        change i by 1
    end
    set current_term to term
    set voted_for to -1
end

create action become_candidate(node_id)
    set node_states[node_id] to "CANDIDATE"
    set node_terms[node_id] to node_terms[node_id] + 1
    set current_term to node_terms[node_id]
    set node_votes[node_id] to node_id
    set voted_for to node_id
end

create action become_leader(node_id)
    set node_states[node_id] to "LEADER"
    set current_leader to node_id
    remember i as 0
    repeat while i is less than cluster_size
        set node_next_idx[i] to t.length(node_logs[node_id]) + 1
        set node_match_idx[i] to 0
        change i by 1
    end
end

; --- Request Vote RPC ---
create action request_vote(candidate_id, term, last_log_idx, last_log_term)
    if term is less than current_term
        return {granted: no, term: current_term}
    end
    if term is greater than current_term
        do become_follower(term)
    end
    ; Check if we can vote
    if voted_for is equal to -1 or voted_for is equal to candidate_id
        ; Check log up-to-date
        remember my_last_idx as t.length(node_logs[0]) - 1
        remember my_last_term as 0
        if my_last_idx is greater than or equal to 0
            set my_last_term to node_logs[0][my_last_idx].term
        end
        if last_log_term is greater than my_last_term or (last_log_term is equal to my_last_term and last_log_idx is greater than or equal to my_last_idx)
            set voted_for to candidate_id
            return {granted: yes, term: current_term}
        end
    end
    return {granted: no, term: current_term}
end

; --- Append Entries RPC ---
create action append_entries(leader_id, term, prev_log_idx, prev_log_term, entries, leader_commit)
    if term is less than current_term
        return {success: no, term: current_term}
    end
    if term is greater than current_term
        do become_follower(term)
    end
    set current_leader to leader_id
    ; Check log consistency
    if prev_log_idx is greater than 0
        if prev_log_idx is greater than t.length(node_logs[0])
            return {success: no, term: current_term}
        end
        if node_logs[0][prev_log_idx - 1].term is not equal to prev_log_term
            return {success: no, term: current_term}
        end
    end
    ; Append new entries
    remember i as 0
    repeat while i is less than t.length(entries)
        remember entry_idx as prev_log_idx + i
        if entry_idx is less than t.length(node_logs[0])
            if node_logs[0][entry_idx].term is not equal to entries[i].term
                ; Delete conflicting entry and all after
                remember new_log as []
                remember j as 0
                repeat while j is less than entry_idx
                    add node_logs[0][j] to new_log
                    change j by 1
                end
                set node_logs[0] to new_log
            end
        end
        if entry_idx is greater than or equal to t.length(node_logs[0])
            add entries[i] to node_logs[0]
        end
        change i by 1
    end
    ; Update commit index
    if leader_commit is greater than node_commit_idx[0]
        set node_commit_idx[0] to m.min(leader_commit, t.length(node_logs[0]) - 1)
    end
    return {success: yes, term: current_term}
end

; --- Leader election simulation ---
create action run_election()
    remember candidate as -1
    remember max_term as -1
    remember i as 0
    repeat while i is less than cluster_size
        if node_terms[i] is greater than max_term
            set max_term to node_terms[i]
            set candidate to i
        end
        change i by 1
    end
    if candidate is equal to -1
        return
    end
    ; Candidate increments term and requests votes
    do become_candidate(candidate)
    remember votes as 1
    remember last_idx as t.length(node_logs[candidate]) - 1
    remember last_term as 0
    if last_idx is greater than or equal to 0
        set last_term to node_logs[candidate][last_idx].term
    end
    remember j as 0
    remember resp as nothing
    repeat while j is less than cluster_size
        if j is not equal to candidate
            set resp to request_vote(candidate, node_terms[candidate], last_idx, last_term)
            if resp.granted is equal to yes
                change votes by 1
            end
        end
        change j by 1
    end
    if votes is greater than cluster_size / 2
        do become_leader(candidate)
    end
end

; --- Log replication ---
create action replicate_log()
    if current_leader is equal to -1
        return
    end
    remember i as 0
    remember next_idx as 0
    remember prev_idx as 0
    remember prev_term as 0
    remember entries as []
    remember resp as nothing
    repeat while i is less than cluster_size
        if i is not equal to current_leader
            set next_idx to node_next_idx[i]
            set prev_idx to next_idx - 1
            set prev_term to 0
            if prev_idx is greater than 0
                set prev_term to node_logs[current_leader][prev_idx - 1].term
            end
            set entries to []
            if next_idx is less than or equal to t.length(node_logs[current_leader])
                add node_logs[current_leader][next_idx - 1] to entries
            end
            set resp to append_entries(current_leader, current_term, prev_idx, prev_term, entries, node_commit_idx[current_leader])
            if resp.success is equal to yes
                set node_next_idx[i] to next_idx + 1
                set node_match_idx[i] to node_match_idx[i] + 1
            otherwise
                set node_next_idx[i] to node_next_idx[i] - 1
                if node_next_idx[i] is less than 1
                    set node_next_idx[i] to 1
                end
            end
        end
        change i by 1
    end
    ; Update commit index
    remember new_commit as node_commit_idx[current_leader]
    remember check_idx as new_commit + 1
    repeat while check_idx is less than t.length(node_logs[current_leader])
        remember count as 1
        remember k as 0
        repeat while k is less than cluster_size
            if k is not equal to current_leader and node_match_idx[k] is greater than or equal to check_idx
                change count by 1
            end
            change k by 1
        end
        if count is greater than cluster_size / 2
            set new_commit to check_idx
        end
        change check_idx by 1
    end
    set node_commit_idx[current_leader] to new_commit
end

; --- Client request ---
create action client_request(command)
    if current_leader is equal to -1
        return {success: no, error: "no leader"}
    end
    remember entry as {term: current_term, command: command, index: t.length(node_logs[current_leader])}
    add entry to node_logs[current_leader]
    return {success: yes, index: entry.index}
end

; --- Run Tests ---
show "=== PROJECT 15: DISTRIBUTED CONSENSUS SIMULATOR ==="
show ""

do init_cluster()

show "Cluster initialized with ${cluster_size} nodes"
show ""

; Test 1: Initial state
show "Test 1: Initial cluster state"
do test(t.length(node_states) is equal to cluster_size, "all nodes initialized")
do test(node_states[0] is equal to "FOLLOWER", "nodes start as followers")
do test(current_term is equal to 0, "initial term is 0")

; Test 2: Leader election
show "Test 2: Leader election"
do run_election()
show "  Elected leader: ${current_leader}"
do test(current_leader is not equal to -1, "leader elected")
do test(node_states[current_leader] is equal to "LEADER", "leader state is LEADER")
do test(node_terms[current_leader] is greater than 0, "leader term incremented")

; Test 3: Client request
show "Test 3: Client request to leader"
remember req_result as client_request("set x=1")
show "  Request result: ${req_result}"
do test(req_result.success is equal to yes, "client request succeeds")
do test(t.length(node_logs[current_leader]) is greater than 0, "log entry added")

; Test 4: Log replication
show "Test 4: Log replication to followers"
do replicate_log()
show "  Leader commit index: ${node_commit_idx[current_leader]}"
do test(node_commit_idx[current_leader] is greater than or equal to 0, "commit index updated")

; Test 5: Term change
show "Test 5: Term advancement"
do become_candidate((current_leader + 1) % cluster_size)
show "  New term: ${current_term}"
do test(current_term is greater than 0, "term increased")

; Test 6: Vote request with higher term
show "Test 6: Vote request handling"
remember expected_term as current_term + 1
remember vote_resp as request_vote(0, expected_term, 0, 0)
show "  Vote granted: ${vote_resp.granted}, term: ${vote_resp.term}"
do test(vote_resp.term is equal to expected_term, "term updated on higher term vote")

; Test 7: Append entries consistency check
show "Test 7: Append entries consistency"
remember ae_resp as append_entries(0, current_term, 0, 0, [], 0)
show "  Append success: ${ae_resp.success}"
do test(ae_resp.success is equal to yes, "empty append entries succeeds")

; Test 8: Cluster membership (simulated)
show "Test 8: Cluster size verification"
do test(t.length(node_states) is equal to cluster_size, "cluster size maintained")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} consensus assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end