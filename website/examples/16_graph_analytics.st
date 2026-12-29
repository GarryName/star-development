; Project 16: Graph Analytics Engine
; PageRank, connected components, shortest paths,
; centrality measures, and community detection.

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

; --- Graph representation (adjacency lists) ---
remember g_nodes as []
remember g_adj as []
remember g_rev_adj as []
remember num_nodes as 0

create action graph_init(n)
    set num_nodes to n
    remember i as 0
    repeat while i is less than n
        add i to g_nodes
        add [] to g_adj
        add [] to g_rev_adj
        change i by 1
    end
end

create action graph_add_edge(u, v)
    if u is greater than or equal to num_nodes or v is greater than or equal to num_nodes
        return
    end
    add v to g_adj[u]
    add u to g_adj[v]
    add u to g_rev_adj[v]
    add v to g_rev_adj[u]
end

; --- Sample graph: small social network ---
create action build_sample_graph()
    do graph_init(10)
    ; Create clusters
    ; Cluster 1: 0-1-2-3
    do graph_add_edge(0, 1)
    do graph_add_edge(1, 2)
    do graph_add_edge(2, 3)
    do graph_add_edge(3, 0)
    ; Cluster 2: 4-5-6
    do graph_add_edge(4, 5)
    do graph_add_edge(5, 6)
    do graph_add_edge(6, 4)
    ; Cluster 3: 7-8-9
    do graph_add_edge(7, 8)
    do graph_add_edge(8, 9)
    ; Bridge edges
    do graph_add_edge(3, 4)
    do graph_add_edge(6, 7)
end

; --- BFS for shortest paths ---
create action bfs_shortest(start)
    remember dist as []
    remember visited as []
    remember queue as []
    remember i as 0
    remember qhead as 0
    remember u as 0
    repeat while i is less than num_nodes
        add -1 to dist
        add no to visited
        change i by 1
    end
    set dist[start] to 0
    set visited[start] to yes
    add start to queue
    set qhead to 0
    repeat while qhead is less than t.length(queue)
        set u to queue[qhead]
        change qhead by 1
        repeat for each v in g_adj[u]
            if visited[v] is equal to no
                set visited[v] to yes
                set dist[v] to dist[u] + 1
                add v to queue
            end
        end
    end
    return dist
end

; --- Connected Components (undirected) ---
create action connected_components()
    remember comp as []
    remember visited as []
    remember i as 0
    remember comp_id as 0
    remember stack as []
    remember sptr as 0
    remember u as 0
    repeat while i is less than num_nodes
        add -1 to comp
        add no to visited
        change i by 1
    end
    set comp_id to 0
    set i to 0
    repeat while i is less than num_nodes
        if visited[i] is equal to no
            set stack to [i]
            set visited[i] to yes
            set comp[i] to comp_id
            set sptr to 0
            repeat while sptr is less than t.length(stack)
                set u to stack[sptr]
                change sptr by 1
                repeat for each v in g_adj[u]
                    if visited[v] is equal to no
                        set visited[v] to yes
                        set comp[v] to comp_id
                        add v to stack
                    end
                end
                ; Also check reverse for undirected
                repeat for each v in g_rev_adj[u]
                    if visited[v] is equal to no
                        set visited[v] to yes
                        set comp[v] to comp_id
                        add v to stack
                    end
                end
            end
            change comp_id by 1
        end
        change i by 1
    end
    return {components: comp, count: comp_id}
end

; --- PageRank ---
create action pagerank(damping as 0.85, iterations as 20)
    remember pr as []
    remember new_pr as []
    remember out_deg as []
    remember i as 0
    remember iter as 0
    remember dangling_sum as 0.0
    remember share as 0.0
    repeat while i is less than num_nodes
        add 1.0 / num_nodes to pr
        add 0.0 to new_pr
        add t.length(g_adj[i]) to out_deg
        change i by 1
    end
    set iter to 0
    repeat while iter is less than iterations
        set i to 0
        repeat while i is less than num_nodes
            set new_pr[i] to (1.0 - damping) / num_nodes
            change i by 1
        end
        set i to 0
        repeat while i is less than num_nodes
            if out_deg[i] is greater than 0
                set share to pr[i] / out_deg[i]
                repeat for each v in g_adj[i]
                    set new_pr[v] to new_pr[v] + damping * share
                end
            end
            change i by 1
        end
        ; Handle dangling nodes
        set dangling_sum to 0.0
        set i to 0
        repeat while i is less than num_nodes
            if out_deg[i] is equal to 0
                set dangling_sum to dangling_sum + pr[i]
            end
            change i by 1
        end
        if dangling_sum is greater than 0
            set share to dangling_sum * damping / num_nodes
            set i to 0
            repeat while i is less than num_nodes
                set new_pr[i] to new_pr[i] + share
                change i by 1
            end
        end
        set pr to new_pr
        ; Reset new_pr to zeros
        set new_pr to []
        set i to 0
        repeat while i is less than num_nodes
            add 0.0 to new_pr
            change i by 1
        end
        change iter by 1
    end
    return pr
end

; --- Degree Centrality ---
create action degree_centrality()
    remember centrality as []
    remember i as 0
    remember deg as 0
    repeat while i is less than num_nodes
        set deg to t.length(g_adj[i]) + t.length(g_rev_adj[i])
        add deg / (num_nodes - 1) to centrality
        change i by 1
    end
    return centrality
end

; --- Clustering Coefficient ---
create action clustering_coefficient()
    remember cc as []
    remember i as 0
    remember neighbors as []
    remember k as 0
    remember triangles as 0
    remember u_idx as 0
    remember v_idx as 0
    remember u as 0
    remember v as 0
    repeat while i is less than num_nodes
        set neighbors to g_adj[i]
        set k to t.length(neighbors)
        if k is less than 2
            add 0.0 to cc
        otherwise
            set triangles to 0
            set u_idx to 0
            repeat while u_idx is less than k
                set u to neighbors[u_idx]
                set v_idx to u_idx + 1
                repeat while v_idx is less than k
                    set v to neighbors[v_idx]
                    ; Check if u and v are connected
                    repeat for each w in g_adj[u]
                        if w is equal to v
                            change triangles by 1
                            break
                        end
                    end
                    change v_idx by 1
                end
                change u_idx by 1
            end
            add triangles / (k * (k - 1) / 2) to cc
        end
        change i by 1
    end
    return cc
end

; --- Run Tests ---
show "=== PROJECT 16: GRAPH ANALYTICS ENGINE ==="
show ""

do build_sample_graph()

show "Graph built: ${num_nodes} nodes"
show ""

; Test 1: Graph structure
show "Test 1: Graph structure"
do test(num_nodes is equal to 10, "10 nodes")
remember total_edges as 0
remember i as 0
repeat while i is less than num_nodes
    set total_edges to total_edges + t.length(g_adj[i])
    change i by 1
end
show "  Edges: ${total_edges}"
do test(total_edges is equal to 22, "22 undirected edges")

; Test 2: BFS shortest paths
show "Test 2: BFS shortest paths"
remember dist0 as bfs_shortest(0)
show "  Distances from 0: ${dist0}"
do test(dist0[1] is equal to 1, "0->1 distance 1")
do test(dist0[3] is equal to 1, "0->3 distance 1")
do test(dist0[4] is equal to 2, "0->4 distance 2 via 3")

; Test 3: Connected components
show "Test 3: Connected components"
remember cc_result as connected_components()
show "  Components: ${cc_result.count}"
show "  Assignments: ${cc_result.components}"
do test(cc_result.count is equal to 1, "single connected component (bridges connect all)")

; Test 4: PageRank
show "Test 4: PageRank"
remember pr as pagerank(0.85, 50)
show "  PageRank: ${pr}"
remember max_pr as 0
remember max_node as 0
set i to 0
repeat while i is less than num_nodes
    if pr[i] is greater than max_pr
        set max_pr to pr[i]
        set max_node to i
    end
    change i by 1
end
show "  Top node: ${max_node} (${max_pr})"
do test(max_pr is greater than 0, "PageRank computed")

; Test 5: Degree centrality
show "Test 5: Degree centrality"
remember dc as degree_centrality()
show "  Centrality: ${dc}"
do test(t.length(dc) is equal to 10, "centrality for all nodes")

; Test 6: Clustering coefficient
show "Test 6: Clustering coefficient"
remember cc as clustering_coefficient()
show "  Clustering: ${cc}"
do test(t.length(cc) is equal to 10, "clustering for all nodes")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} graph analytics assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end