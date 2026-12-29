; Project 27: Minimax Game Tree with Alpha-Beta Pruning
; A depth-limited Tic-Tac-Toe player with terminal scoring, line-potential
; evaluation, deterministic move selection, and pruning statistics.

use text as t

; --- Test harness ---
remember tests_run as 0
remember failures as []
remember winning_lines as [
    [0, 1, 2], [3, 4, 5], [6, 7, 8],
    [0, 3, 6], [1, 4, 7], [2, 5, 8],
    [0, 4, 8], [2, 4, 6]
]

create action check(condition, message)
    change tests_run by 1
    if condition is equal to no
        add message to failures
        show "FAIL: ${message}"
    end
end

; --- Board and state helpers ---
create action make_board()
    return ["", "", "", "", "", "", "", "", ""]
end

create action board_winner(board)
    remember line_index as 0
    remember line as []
    remember first as ""
    repeat while line_index is less than t.length(winning_lines)
        set line to winning_lines[line_index]
        set first to board[line[0]]
        if first is not equal to "" and first is equal to board[line[1]] and first is equal to board[line[2]]
            return first
        end
        change line_index by 1
    end
    return ""
end

create action board_state(board)
    remember result as board_winner(board)
    if result is equal to "X"
        return "X"
    end
    if result is equal to "O"
        return "O"
    end
    remember index as 0
    repeat while index is less than 9
        if board[index] is equal to ""
            return "ongoing"
        end
        change index by 1
    end
    return "draw"
end

create action valid_move(board, position)
    if position is less than 0 or position is greater than 8
        return no
    end
    return board[position] is equal to ""
end

create action apply_move(board, position, mark)
    if valid_move(board, position) is equal to no
        return no
    end
    set board[position] to mark
    return yes
end

; --- Leaf heuristic ---
create action evaluate_board(board, perspective)
    remember score as 0
    remember line_index as 0
    remember line as []
    remember own_count as 0
    remember other_count as 0
    remember cell_index as 0
    remember mark as ""
    repeat while line_index is less than t.length(winning_lines)
        set line to winning_lines[line_index]
        set own_count to 0
        set other_count to 0
        set cell_index to 0
        repeat while cell_index is less than 3
            set mark to board[line[cell_index]]
            if mark is equal to perspective
                change own_count by 1
            end
            if mark is not equal to perspective and mark is not equal to ""
                change other_count by 1
            end
            change cell_index by 1
        end
        if other_count is equal to 0
            set score to score + own_count * own_count
        end
        if own_count is equal to 0
            set score to score - other_count * other_count
        end
        change line_index by 1
    end
    return score
end

; --- Minimax with alpha-beta pruning ---
create action alpha_beta(board, current_mark, perspective, alpha, beta, depth, max_depth, stats)
    set stats.nodes to stats.nodes + 1
    remember state as board_state(board)
    if state is equal to perspective
        return {score: 100 - depth, move: -1}
    end
    if state is equal to "draw"
        return {score: 0, move: -1}
    end
    if state is not equal to "ongoing"
        return {score: depth - 100, move: -1}
    end
    if depth is greater than or equal to max_depth
        return {score: evaluate_board(board, perspective), move: -1}
    end
    remember maximizing as current_mark is equal to perspective
    remember best_score as -10000
    if maximizing is equal to no
        set best_score to 10000
    end
    remember best_move as -1
    remember position as 0
    remember child_mark as ""
    remember child_result as nothing
    remember score as 0
    repeat while position is less than 9
        if board[position] is equal to ""
            set board[position] to current_mark
            if current_mark is equal to "X"
                set child_mark to "O"
            otherwise
                set child_mark to "X"
            end
            set child_result to alpha_beta(board, child_mark, perspective, alpha, beta, depth + 1, max_depth, stats)
            set board[position] to ""
            set score to child_result.score
            if maximizing is equal to yes
                if score is greater than best_score
                    set best_score to score
                    set best_move to position
                end
                if best_score is greater than alpha
                    set alpha to best_score
                end
            otherwise
                if score is less than best_score
                    set best_score to score
                    set best_move to position
                end
                if best_score is less than beta
                    set beta to best_score
                end
            end
            if beta is less than or equal to alpha
                set stats.pruned to stats.pruned + 1
                break
            end
        end
        change position by 1
    end
    return {score: best_score, move: best_move}
end

create action choose_move(board, player, max_depth)
    remember stats as {nodes: 0, pruned: 0}
    remember result as alpha_beta(board, player, player, -10000, 10000, 0, max_depth, stats)
    return {move: result.move, score: result.score, nodes: stats.nodes, pruned: stats.pruned}
end

; --- Tests ---
show "=== PROJECT 27: MINIMAX WITH ALPHA-BETA ==="

; Test 1: Board states and winner recognition
show "Test 1: Board state recognition"
remember x_win as ["X", "X", "X", "O", "", "O", "", "", ""]
remember o_win as ["O", "X", "", "O", "X", "", "O", "", ""]
remember draw_board as ["X", "O", "X", "X", "O", "O", "O", "X", "X"]
remember open_board as make_board()
do check(board_state(x_win) is equal to "X", "X row win recognized")
do check(board_state(o_win) is equal to "O", "O column win recognized")
do check(board_state(draw_board) is equal to "draw", "full board draw recognized")
do check(board_state(open_board) is equal to "ongoing", "empty board ongoing")

; Test 2: Move legality
show "Test 2: Move legality"
remember legal_board as make_board()
do check(valid_move(legal_board, 4) is equal to yes, "empty cell is legal")
do check(apply_move(legal_board, 4, "X") is equal to yes, "legal move applied")
do check(valid_move(legal_board, 4) is equal to no, "occupied cell is not legal")
do check(apply_move(legal_board, 4, "O") is equal to no, "occupied cell rejects move")
do check(valid_move(legal_board, 9) is equal to no, "out-of-range cell rejects move")

; Test 3: Heuristic scoring
show "Test 3: Leaf evaluation"
remember threat_board as ["X", "X", "", "O", "", "", "", "", ""]
remember x_eval as evaluate_board(threat_board, "X")
remember o_eval as evaluate_board(threat_board, "O")
do check(x_eval is greater than o_eval, "heuristic favors open X line")
do check(evaluate_board(make_board(), "X") is equal to 0, "empty board heuristic neutral")

; Test 4: Immediate winning move
show "Test 4: Take an immediate win"
remember win_move_board as ["X", "X", "", "O", "O", "", "", "", ""]
remember win_choice as choose_move(win_move_board, "X", 5)
do check(win_choice.move is equal to 2, "minimax takes immediate win")
do check(win_choice.score is greater than 0, "winning score positive")

; Test 5: Block an immediate opponent win
show "Test 5: Block opponent threat"
remember block_board as ["X", "X", "", "O", "", "", "", "", ""]
remember block_choice as choose_move(block_board, "O", 5)
do check(block_choice.move is equal to 2, "minimax blocks row threat")
do check(block_choice.nodes is greater than 1, "search visits child nodes")

; Test 6: Do not choose occupied cells
show "Test 6: Legal move from tactical position"
remember tactical_board as ["X", "O", "X", "", "O", "", "", "X", ""]
remember tactical_choice as choose_move(tactical_board, "O", 5)
do check(valid_move(tactical_board, tactical_choice.move) is equal to yes, "chosen move is empty")

; Test 7: Alpha-beta pruning engages
show "Test 7: Alpha-beta pruning statistics"
remember prune_board as ["X", "O", "X", "O", "X", "", "", "", ""]
remember prune_choice as choose_move(prune_board, "O", 6)
do check(prune_choice.nodes is greater than 0, "node counter increments")
do check(prune_choice.pruned is greater than 0, "at least one branch pruned")

; Test 8: Input board remains unchanged after search
show "Test 8: Search does not mutate caller board"
remember before_search as ["X", "", "O", "", "", "", "", "", ""]
remember before_copy as ["X", "", "O", "", "", "", "", "", ""]
remember search_result as choose_move(before_search, "X", 4)
do check(before_search is equal to before_copy, "board restored after recursive search")
do check(valid_move(before_search, search_result.move) is equal to yes, "returned move still available")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} minimax assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end