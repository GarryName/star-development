; Project 19: Neural Network Micro-Framework
; Multi-layer perceptron with forward/backward propagation,
; gradient descent, and multiple activation functions.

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

; --- Math utilities ---
create action exp(x)
    ; Taylor series approximation: exp(x) = 1 + x + x^2/2! + x^3/3! + ...
    ; For large negative x, use exp(x) = 1/exp(-x)
    if x is less than 0
        remember pos_exp as exp(0 - x)
        return 1 / pos_exp
    end
    remember result as 1
    remember term as 1
    remember i as 1
    repeat while i is less than 20
        set term to term * x / i
        set result to result + term
        change i by 1
    end
    return result
end

create action tanh(x)
    ; tanh(x) = (exp(2x) - 1) / (exp(2x) + 1)
    remember e2x as exp(2 * x)
    return (e2x - 1) / (e2x + 1)
end

; --- Matrix operations ---
create action mat_create(rows, cols, init_val)
    remember mat as []
    remember i as 0
    remember row as []
    remember j as 0
    repeat while i is less than rows
        set row to []
        set j to 0
        repeat while j is less than cols
            if init_val is equal to "random"
                add (r.decimal() * 2 - 1) to row
            otherwise
                add init_val to row
            end
            change j by 1
        end
        add row to mat
        change i by 1
    end
    return mat
end

create action mat_zeros(rows, cols)
    return mat_create(rows, cols, 0)
end

create action mat_ones(rows, cols)
    return mat_create(rows, cols, 1)
end

create action mat_random(rows, cols)
    return mat_create(rows, cols, "random")
end

create action mat_shape(mat)
    if t.length(mat) is equal to 0
        return {rows: 0, cols: 0}
    end
    return {rows: t.length(mat), cols: t.length(mat[0])}
end

create action mat_get(mat, row, col)
    return mat[row][col]
end

create action mat_set(mat, row, col, val)
    set mat[row][col] to val
end

create action mat_add(a, b)
    remember shape as mat_shape(a)
    remember result as mat_zeros(shape.rows, shape.cols)
    remember i as 0
    remember j as 0
    repeat while i is less than shape.rows
        set j to 0
        repeat while j is less than shape.cols
            set result[i][j] to a[i][j] + b[i][j]
            change j by 1
        end
        change i by 1
    end
    return result
end

create action mat_sub(a, b)
    remember shape as mat_shape(a)
    remember result as mat_zeros(shape.rows, shape.cols)
    remember i as 0
    remember j as 0
    repeat while i is less than shape.rows
        set j to 0
        repeat while j is less than shape.cols
            set result[i][j] to a[i][j] - b[i][j]
            change j by 1
        end
        change i by 1
    end
    return result
end

create action mat_mul_elem(a, b)
    remember shape as mat_shape(a)
    remember result as mat_zeros(shape.rows, shape.cols)
    remember i as 0
    remember j as 0
    repeat while i is less than shape.rows
        set j to 0
        repeat while j is less than shape.cols
            set result[i][j] to a[i][j] * b[i][j]
            change j by 1
        end
        change i by 1
    end
    return result
end

create action mat_mul(a, b)
    remember sa as mat_shape(a)
    remember sb as mat_shape(b)
    if sa.cols is not equal to sb.rows
        return nothing
    end
    remember result as mat_zeros(sa.rows, sb.cols)
    remember i as 0
    remember j as 0
    remember k as 0
    remember sum as 0
    repeat while i is less than sa.rows
        set j to 0
        repeat while j is less than sb.cols
            set sum to 0
            set k to 0
            repeat while k is less than sa.cols
                set sum to sum + a[i][k] * b[k][j]
                change k by 1
            end
            set result[i][j] to sum
            change j by 1
        end
        change i by 1
    end
    return result
end

create action mat_transpose(mat)
    remember shape as mat_shape(mat)
    remember result as mat_zeros(shape.cols, shape.rows)
    remember i as 0
    remember j as 0
    repeat while i is less than shape.rows
        set j to 0
        repeat while j is less than shape.cols
            set result[j][i] to mat[i][j]
            change j by 1
        end
        change i by 1
    end
    return result
end

create action mat_scalar_mul(mat, scalar)
    remember shape as mat_shape(mat)
    remember result as mat_zeros(shape.rows, shape.cols)
    remember i as 0
    remember j as 0
    repeat while i is less than shape.rows
        set j to 0
        repeat while j is less than shape.cols
            set result[i][j] to mat[i][j] * scalar
            change j by 1
        end
        change i by 1
    end
    return result
end

create action mat_map(mat, func)
    remember shape as mat_shape(mat)
    remember result as mat_zeros(shape.rows, shape.cols)
    remember i as 0
    remember j as 0
    remember s as 0
    remember t as 0
    repeat while i is less than shape.rows
        set j to 0
        repeat while j is less than shape.cols
            if func is equal to "sigmoid"
                set result[i][j] to 1 / (1 + exp(-mat[i][j]))
            end
            if func is equal to "sigmoid_deriv"
                set s to 1 / (1 + exp(-mat[i][j]))
                set result[i][j] to s * (1 - s)
            end
            if func is equal to "relu"
                if mat[i][j] is greater than 0
                    set result[i][j] to mat[i][j]
                otherwise
                    set result[i][j] to 0
                end
            end
            if func is equal to "relu_deriv"
                if mat[i][j] is greater than 0
                    set result[i][j] to 1
                otherwise
                    set result[i][j] to 0
                end
            end
            if func is equal to "tanh"
                set result[i][j] to tanh(mat[i][j])
            end
            if func is equal to "tanh_deriv"
                set t to tanh(mat[i][j])
                set result[i][j] to 1 - t * t
            end
            if func is equal to "square"
                set result[i][j] to mat[i][j] * mat[i][j]
            end
            change j by 1
        end
        change i by 1
    end
    return result
end

create action mat_sum(mat)
    remember total as 0
    remember i as 0
    remember j as 0
    repeat while i is less than t.length(mat)
        set j to 0
        repeat while j is less than t.length(mat[i])
            set total to total + mat[i][j]
            change j by 1
        end
        change i by 1
    end
    return total
end

create action mat_mean(mat)
    remember shape as mat_shape(mat)
    return mat_sum(mat) / (shape.rows * shape.cols)
end

; --- Activation functions ---
create action sigmoid(x)
    return 1 / (1 + exp(-x))
end

create action sigmoid_deriv(x)
    remember s as sigmoid(x)
    return s * (1 - s)
end

create action relu(x)
    if x is greater than 0
        return x
    end
    return 0
end

create action relu_deriv(x)
    if x is greater than 0
        return 1
    end
    return 0
end

create action tanh_activation(x)
    return tanh(x)
end

create action tanh_deriv(x)
    remember t as tanh(x)
    return 1 - t * t
end

; --- Layer class ---
create action layer_create(input_size, output_size, activation)
    remember weights as mat_random(input_size, output_size)
    remember biases as mat_zeros(1, output_size)
    return {weights: weights, biases: biases, activation: activation, input_size: input_size, output_size: output_size}
end

create action layer_forward(layer, input)
    remember z as mat_mul(input, layer.weights)
    ; Broadcast biases to match batch size
    remember batch_size as t.length(input)
    remember bias_row as layer.biases[0]
    remember biases_expanded as []
    remember i as 0
    repeat while i is less than batch_size
        add bias_row to biases_expanded
        change i by 1
    end
    remember biased as mat_add(z, biases_expanded)
    remember activated as mat_map(biased, layer.activation)
    return {z: z, a: activated}
end

create action layer_backward(layer, input, dz, learning_rate)
    remember m as t.length(input)
    remember dw as mat_mul(mat_transpose(input), dz)
    set dw to mat_scalar_mul(dw, 1 / m)
    remember db as mat_zeros(1, layer.output_size)
    remember i as 0
    remember j as 0
    repeat while i is less than m
        set j to 0
        repeat while j is less than layer.output_size
            set db[0][j] to db[0][j] + dz[i][j]
            change j by 1
        end
        change i by 1
    end
    set db to mat_scalar_mul(db, 1 / m)
    remember dx as mat_mul(dz, mat_transpose(layer.weights))
    remember new_weights as mat_sub(layer.weights, mat_scalar_mul(dw, learning_rate))
    remember new_biases as mat_sub(layer.biases, mat_scalar_mul(db, learning_rate))
    return {dx: dx, weights: new_weights, biases: new_biases}
end

; --- Network ---
create action net_create(layers)
    return {layers: layers}
end

create action net_forward(net, input)
    remember current as input
    remember caches as []
    repeat for each layer in net.layers
        remember cache as layer_forward(layer, current)
        add cache to caches
        set current to cache.a
    end
    return {output: current, caches: caches}
end

create action net_backward(net, input, target, caches, learning_rate)
    remember m as t.length(input)
    remember output as caches[t.length(caches) - 1].a
    remember dz as mat_sub(output, target)
    remember i as t.length(net.layers) - 1
    remember layer as nothing
    remember prev_a as nothing
    remember da as nothing
    remember back as nothing
    repeat while i is greater than or equal to 0
        set layer to net.layers[i]
        set prev_a to nothing
        if i is equal to 0
            set prev_a to input
        otherwise
            set prev_a to caches[i - 1].a
        end
        if layer.activation is equal to "sigmoid"
            set da to mat_map(caches[i].z, "sigmoid_deriv")
            set dz to mat_mul_elem(dz, da)
        end
        if layer.activation is equal to "relu"
            set da to mat_map(caches[i].z, "relu_deriv")
            set dz to mat_mul_elem(dz, da)
        end
        if layer.activation is equal to "tanh"
            set da to mat_map(caches[i].z, "tanh_deriv")
            set dz to mat_mul_elem(dz, da)
        end
        set back to layer_backward(layer, prev_a, dz, learning_rate)
        set dz to back.dx
        set net.layers[i] to {weights: back.weights, biases: back.biases, activation: layer.activation, input_size: layer.input_size, output_size: layer.output_size}
        change i by -1
    end
end

create action net_train(net, X, y, epochs, learning_rate)
    remember losses as []
    remember epoch as 0
    remember forward as nothing
    remember loss as 0
    repeat while epoch is less than epochs
        set forward to net_forward(net, X)
        set loss to mse_loss(forward.output, y)
        add loss to losses
        do net_backward(net, X, y, forward.caches, learning_rate)
        change epoch by 1
    end
    return losses
end

create action net_predict(net, X)
    remember forward as net_forward(net, X)
    return forward.output
end

create action mse_loss(pred, target)
    remember diff as mat_sub(pred, target)
    remember sq as mat_map(diff, "square")
    return mat_mean(sq)
end

; --- Test helpers ---
create action make_xor_data()
    remember X as [[0, 0], [0, 1], [1, 0], [1, 1]]
    remember y as [[0], [1], [1], [0]]
    return {X: X, y: y}
end

; --- Run Tests ---
show "=== PROJECT 19: NEURAL NETWORK MICRO-FRAMEWORK ==="
show ""

; Test 1: Matrix operations
show "Test 1: Matrix operations"
remember A as [[1, 2], [3, 4]]
remember B as [[5, 6], [7, 8]]
remember C as mat_mul(A, B)
show "  A*B = ${C}"
do test(C[0][0] is equal to 19, "mat_mul correct")
remember D as mat_transpose(A)
show "  A^T = ${D}"
do test(D[0][1] is equal to 3, "transpose correct")

; Test 2: Activation functions
show "Test 2: Activation functions"
do test(sigmoid(0) is equal to 0.5, "sigmoid(0) = 0.5")
do test(sigmoid(10) is greater than 0.99, "sigmoid(10) ~ 1")
do test(relu(-5) is equal to 0, "relu(-5) = 0")
do test(relu(5) is equal to 5, "relu(5) = 5")
do test(tanh_activation(0) is equal to 0, "tanh(0) = 0")

; Test 3: Matrix map with activations
show "Test 3: Matrix map with activations"
remember M as [[0, 1], [-1, 2]]
remember S as mat_map(M, "sigmoid")
show "  sigmoid(M) = ${S}"
do test(S[0][0] is equal to 0.5, "sigmoid map correct")
remember R as mat_map(M, "relu")
show "  relu(M) = ${R}"
do test(R[0][0] is equal to 0 and R[1][1] is equal to 2, "relu map correct")

; Test 4: Layer forward pass
show "Test 4: Layer forward pass"
remember layer as layer_create(2, 3, "sigmoid")
remember input as [[0.5, 0.3]]
remember out as layer_forward(layer, input)
show "  Output shape: ${t.length(out.a)}x${t.length(out.a[0])}"
do test(t.length(out.a) is equal to 1 and t.length(out.a[0]) is equal to 3, "forward shape correct")

; Test 5: Network creation
show "Test 5: Network creation"
remember l1 as layer_create(2, 4, "relu")
remember l2 as layer_create(4, 1, "sigmoid")
remember net as net_create([l1, l2])
show "  Network: ${t.length(net.layers)} layers"
do test(t.length(net.layers) is equal to 2, "network has 2 layers")

; Test 6: Network forward pass
show "Test 6: Network forward pass"
remember X as [[0, 0], [0, 1], [1, 0], [1, 1]]
remember fwd as net_forward(net, X)
show "  Output shape: ${t.length(fwd.output)}x${t.length(fwd.output[0])}"
do test(t.length(fwd.output) is equal to 4, "batch forward correct")

; Test 7: MSE Loss
show "Test 7: MSE Loss"
remember pred as [[0.1], [0.9], [0.8], [0.2]]
remember target as [[0], [1], [1], [0]]
remember loss as mse_loss(pred, target)
show "  MSE Loss: ${loss}"
do test(loss is greater than 0, "loss positive")

; Test 8: Training on XOR
show "Test 8: Training on XOR (1000 epochs)"
remember data as make_xor_data()
remember l1b as layer_create(2, 8, "relu")
remember l2b as layer_create(8, 1, "sigmoid")
remember net2 as net_create([l1b, l2b])
remember losses as net_train(net2, data.X, data.y, 1000, 0.5)
show "  Initial loss: ${losses[0]}, Final loss: ${losses[999]}"
do test(losses[999] is less than losses[0], "loss decreased")

; Test 9: XOR predictions
show "Test 9: XOR predictions after training"
remember preds as net_predict(net2, data.X)
show "  Predictions: ${preds}"
do test(preds[0][0] is less than 0.5, "0 XOR 0 ~ 0")
do test(preds[1][0] is greater than 0.5, "0 XOR 1 ~ 1")
do test(preds[2][0] is greater than 0.5, "1 XOR 0 ~ 1")
do test(preds[3][0] is less than 0.5, "1 XOR 1 ~ 0")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} neural network assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end