; Project 25: Genetic Algorithm Framework
; A reusable real-valued GA with tournament selection, single-point crossover,
; bounded mutation, elitism, and convergence diagnostics.

use random as r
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

; --- Chromosome and fitness ---
create action clone_genes(genes)
    remember copy as []
    remember index as 0
    repeat while index is less than t.length(genes)
        add genes[index] to copy
        change index by 1
    end
    return copy
end

; Maximize negative squared distance to the target vector.
create action evaluate_fitness(genes, target)
    if t.length(genes) is not equal to t.length(target)
        return -1000000000
    end
    remember score as 0
    remember index as 0
    remember difference as 0
    repeat while index is less than t.length(genes)
        set difference to genes[index] - target[index]
        set score to score - difference * difference
        change index by 1
    end
    return score
end

create action make_individual(genes, target)
    remember copied as clone_genes(genes)
    return {genes: copied, fitness: evaluate_fitness(copied, target)}
end

create action random_individual(gene_count, low, high, target)
    remember genes as []
    remember index as 0
    repeat while index is less than gene_count
        add (low + r.decimal() * (high - low)) to genes
        change index by 1
    end
    return make_individual(genes, target)
end

create action random_population(population_size, gene_count, low, high, target)
    remember population as []
    remember index as 0
    remember individual as nothing
    repeat while index is less than population_size
        set individual to random_individual(gene_count, low, high, target)
        add individual to population
        change index by 1
    end
    return population
end

; --- Selection and reproduction ---
create action best_individual(population)
    if t.length(population) is equal to 0
        return nothing
    end
    remember best as population[0]
    remember index as 1
    repeat while index is less than t.length(population)
        if population[index].fitness is greater than best.fitness
            set best to population[index]
        end
        change index by 1
    end
    return best
end

create action tournament_select(population, tournament_size)
    remember shuffled as r.shuffle(population)
    remember sample_count as tournament_size
    if sample_count is greater than t.length(shuffled)
        set sample_count to t.length(shuffled)
    end
    if sample_count is less than 1
        set sample_count to 1
    end
    remember best as shuffled[0]
    remember index as 1
    repeat while index is less than sample_count
        if shuffled[index].fitness is greater than best.fitness
            set best to shuffled[index]
        end
        change index by 1
    end
    return best
end

create action crossover(parent_a, parent_b)
    remember count as t.length(parent_a.genes)
    remember first as clone_genes(parent_a.genes)
    remember second as clone_genes(parent_b.genes)
    if count is greater than 1
        remember point as r.integer(1, count - 1)
        remember index as point
        remember temp as 0
        repeat while index is less than count
            set temp to first[index]
            set first[index] to second[index]
            set second[index] to temp
            change index by 1
        end
    end
    return {first: first, second: second}
end

create action mutate(genes, mutation_rate, low, high)
    remember result as clone_genes(genes)
    remember index as 0
    repeat while index is less than t.length(result)
        if r.decimal() is less than mutation_rate
            set result[index] to low + r.decimal() * (high - low)
        end
        change index by 1
    end
    return result
end

create action evolve(population, target, generations, tournament_size, mutation_rate, low, high)
    remember generation as 0
    remember next_population as []
    remember elite as nothing
    remember parents as nothing
    remember children as nothing
    remember genes_a as []
    remember genes_b as []
    remember individual as nothing
    remember best_now as nothing
    repeat while generation is less than generations
        set next_population to []
        set elite to best_individual(population)
        add make_individual(elite.genes, target) to next_population
        repeat while t.length(next_population) is less than t.length(population)
            set parents to {first: tournament_select(population, tournament_size), second: tournament_select(population, tournament_size)}
            set children to crossover(parents.first, parents.second)
            set genes_a to mutate(children.first, mutation_rate, low, high)
            set genes_b to mutate(children.second, mutation_rate, low, high)
            set individual to make_individual(genes_a, target)
            add individual to next_population
            if t.length(next_population) is less than t.length(population)
                set individual to make_individual(genes_b, target)
                add individual to next_population
            end
        end
        set population to next_population
        change generation by 1
    end
    return population
end

create action population_statistics(population)
    remember best as best_individual(population)
    remember total as 0
    remember index as 0
    repeat while index is less than t.length(population)
        set total to total + population[index].fitness
        change index by 1
    end
    return {best: best.fitness, mean: total / t.length(population), size: t.length(population)}
end

; --- Tests ---
show "=== PROJECT 25: GENETIC ALGORITHM FRAMEWORK ==="

; Test 1: Fitness scoring
show "Test 1: Fitness scoring"
remember target as [2, -1, 4]
remember exact_fit as evaluate_fitness([2, -1, 4], target)
remember offset_fit as evaluate_fitness([3, -1, 4], target)
do check(exact_fit is equal to 0, "target has zero error")
do check(offset_fit is equal to -1, "fitness is negative squared distance")
do check(evaluate_fitness([2, 0], target) is equal to -1000000000, "wrong chromosome length rejected")

; Test 2: Individual creation and copying
show "Test 2: Individuals and copies"
remember source_genes as [1, 2, 3]
remember individual as make_individual(source_genes, target)
do check(t.length(individual.genes) is equal to 3, "individual genes copied")
do check(individual.fitness is less than 0, "individual fitness computed")
remember copied_genes as clone_genes(source_genes)
set copied_genes[0] to 99
do check(source_genes[0] is equal to 1, "clone does not alias source")

; Test 3: Population generation and statistics
show "Test 3: Population generation"
remember population as random_population(24, 3, -5, 5, target)
remember stats as population_statistics(population)
do check(stats.size is equal to 24, "population size exact")
do check(stats.best is less than or equal to 0, "random fitness bounded by optimum")
do check(stats.mean is less than or equal to stats.best, "mean not above best")
remember bounds_ok as yes
remember pop_index as 0
remember gene_index as 0
repeat while pop_index is less than t.length(population)
    set gene_index to 0
    repeat while gene_index is less than t.length(population[pop_index].genes)
        if population[pop_index].genes[gene_index] is less than -5 or population[pop_index].genes[gene_index] is greater than 5
            set bounds_ok to no
        end
        change gene_index by 1
    end
    change pop_index by 1
end
do check(bounds_ok is equal to yes, "random genes respect bounds")

; Test 4: Tournament selection with full sample returns global best
show "Test 4: Tournament selection"
remember selected as tournament_select(population, t.length(population))
do check(selected.fitness is equal to stats.best, "full tournament returns global best")
remember selected_small as tournament_select(population, 1)
do check(selected_small.fitness is less than or equal to stats.best, "single sample is a population member")

; Test 5: Crossover preserves genes from both parents
show "Test 5: Single-point crossover"
remember parent_a as make_individual([1, 1, 1, 1], [0, 0, 0, 0])
remember parent_b as make_individual([2, 2, 2, 2], [0, 0, 0, 0])
remember children as crossover(parent_a, parent_b)
do check(t.length(children.first) is equal to 4 and t.length(children.second) is equal to 4, "children keep chromosome length")
remember cross_a as yes
remember cross_b as yes
set gene_index to 0
repeat while gene_index is less than 4
    if children.first[gene_index] is not equal to 1 and children.first[gene_index] is not equal to 2
        set cross_a to no
    end
    if children.second[gene_index] is not equal to 1 and children.second[gene_index] is not equal to 2
        set cross_b to no
    end
    change gene_index by 1
end
do check(cross_a is equal to yes and cross_b is equal to yes, "crossover genes come from parents")

; Test 6: Mutation bounds and zero-rate behavior
show "Test 6: Mutation behavior"
remember unchanged as mutate([1, 2, 3], 0, -5, 5)
do check(unchanged is equal to [1, 2, 3], "zero mutation rate preserves genes")
remember mutated as mutate([0, 0, 0, 0], 1, -2, 2)
remember mutation_bounds as yes
remember mutation_index as 0
repeat while mutation_index is less than t.length(mutated)
    if mutated[mutation_index] is less than -2 or mutated[mutation_index] is greater than 2
        set mutation_bounds to no
    end
    change mutation_index by 1
end
do check(mutation_bounds is equal to yes, "mutated genes remain within bounds")
do check(mutated is not equal to [0, 0, 0, 0], "rate-one mutation changes genes")

; Test 7: Evolution with elitism
show "Test 7: Evolution and convergence"
remember target2 as [1.5, -2]
remember population2 as random_population(36, 2, -5, 5, target2)
remember initial_stats as population_statistics(population2)
remember evolved as evolve(population2, target2, 70, 4, 0.12, -5, 5)
remember final_stats as population_statistics(evolved)
do check(t.length(evolved) is equal to 36, "evolution preserves population size")
do check(final_stats.best is greater than or equal to initial_stats.best, "elitism never loses best fitness")
do check(final_stats.best is greater than -1, "population approaches target")
remember evolved_bounds as yes
set pop_index to 0
repeat while pop_index is less than t.length(evolved)
    set gene_index to 0
    repeat while gene_index is less than t.length(evolved[pop_index].genes)
        if evolved[pop_index].genes[gene_index] is less than -5 or evolved[pop_index].genes[gene_index] is greater than 5
            set evolved_bounds to no
        end
        change gene_index by 1
    end
    change pop_index by 1
end
do check(evolved_bounds is equal to yes, "evolved chromosomes respect bounds")

; Test 8: Statistics consistency
show "Test 8: Statistics consistency"
do check(final_stats.mean is less than or equal to final_stats.best, "final mean does not exceed best")
do check(final_stats.size is equal to 36, "statistics report final population size")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} genetic algorithm assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end