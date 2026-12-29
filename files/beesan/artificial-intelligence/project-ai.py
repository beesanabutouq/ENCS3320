import random
import math
import csv
import time
import matplotlib.pyplot as plt


class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y


class ProblemInstance:
    def __init__(self, n, m, seed):
        random.seed(seed)

        self.population = []
        self.weights = []
        self.candidates = []

        for i in range(n):
            self.population.append(Point(random.random() * 100, random.random() * 100))
            self.weights.append(random.randint(1, 10))

        for i in range(m):
            self.candidates.append(Point(random.random() * 100, random.random() * 100))

        self.distances = []
        self.calculate_distances()

    def calculate_distances(self):
        for p in self.population:
            row = []

            for c in self.candidates:
                dx = p.x - c.x
                dy = p.y - c.y
                row.append(math.sqrt(dx * dx + dy * dy))

            self.distances.append(row)


class Solution:
    def __init__(self, size_or_selected):
        if isinstance(size_or_selected, int):
            self.selected = [False] * size_or_selected
        else:
            self.selected = size_or_selected.copy()

    @staticmethod
    def random_solution(size):
        solution = Solution(size)

        rate = 0.10 + random.random() * 0.10
        count = max(1, round(rate * size))

        indexes = list(range(size))
        random.shuffle(indexes)

        for i in range(count):
            solution.selected[indexes[i]] = True

        return solution

    def copy(self):
        return Solution(self.selected)

    def count_hospitals(self):
        count = 0

        for value in self.selected:
            if value:
                count += 1

        return count

    def repair(self):
        if self.count_hospitals() == 0:
            self.selected[random.randint(0, len(self.selected) - 1)] = True

    def selected_hospitals_indexes(self):
        result = ""

        for i in range(len(self.selected)):
            if self.selected[i]:
                result += str(i) + " "

        return result


class CostData:
    def __init__(self, total_cost, travel_cost, hospital_cost,
                 number_of_hospitals, average_weighted_distance):
        self.total_cost = total_cost
        self.travel_cost = travel_cost
        self.hospital_cost = hospital_cost
        self.number_of_hospitals = number_of_hospitals
        self.average_weighted_distance = average_weighted_distance


class FitnessEvaluator:
    @staticmethod
    def evaluate(solution, instance, lambd):
        number_of_hospitals = solution.count_hospitals()

        if number_of_hospitals == 0:
            return CostData(float("inf"), float("inf"), 0, 0, float("inf"))

        travel_cost = 0
        total_weight = 0

        for i in range(len(instance.population)):
            nearest_distance = float("inf")

            for j in range(len(instance.candidates)):
                if solution.selected[j]:
                    if instance.distances[i][j] < nearest_distance:
                        nearest_distance = instance.distances[i][j]

            travel_cost += instance.weights[i] * nearest_distance
            total_weight += instance.weights[i]

        hospital_cost = lambd * number_of_hospitals
        total_cost = travel_cost + hospital_cost
        average_weighted_distance = travel_cost / total_weight

        return CostData(
            total_cost,
            travel_cost,
            hospital_cost,
            number_of_hospitals,
            average_weighted_distance
        )


class Result:
    def __init__(self, algorithm_name, lambd, run, cost_data,
                 runtime_ms, solution, parameter_label):
        self.algorithm_name = algorithm_name
        self.lambd = lambd
        self.run = run
        self.cost_data = cost_data
        self.runtime_ms = runtime_ms
        self.solution = solution
        self.parameter_label = parameter_label


class HillClimbing:
    def __init__(self, max_iterations, neighbors_per_iteration):
        self.max_iterations = max_iterations
        self.neighbors_per_iteration = neighbors_per_iteration

    def solve(self, instance, lambd, run, seed):
        random.seed(seed)
        start_time = time.time()

        current = Solution.random_solution(len(instance.candidates))
        current_cost = FitnessEvaluator.evaluate(current, instance, lambd)

        best = current.copy()
        best_cost = current_cost

        for i in range(self.max_iterations):
            best_neighbor = None
            best_neighbor_cost = None

            for j in range(self.neighbors_per_iteration):
                neighbor = self.make_neighbor(current)
                neighbor_cost = FitnessEvaluator.evaluate(neighbor, instance, lambd)

                if best_neighbor_cost is None or neighbor_cost.total_cost < best_neighbor_cost.total_cost:
                    best_neighbor = neighbor
                    best_neighbor_cost = neighbor_cost

            if best_neighbor_cost.total_cost < current_cost.total_cost:
                current = best_neighbor
                current_cost = best_neighbor_cost

                if current_cost.total_cost < best_cost.total_cost:
                    best = current.copy()
                    best_cost = current_cost
            else:
                break

        runtime_ms = (time.time() - start_time) * 1000

        return Result(
            "Hill Climbing",
            lambd,
            run,
            best_cost,
            runtime_ms,
            best,
            "HC iterations=" + str(self.max_iterations)
        )

    def make_neighbor(self, solution):
        neighbor = solution.copy()

        selected = []
        unselected = []

        for i in range(len(neighbor.selected)):
            if neighbor.selected[i]:
                selected.append(i)
            else:
                unselected.append(i)

        move = random.randint(0, 2)

        if move == 0 and len(unselected) > 0:
            index = random.choice(unselected)
            neighbor.selected[index] = True

        elif move == 1 and len(selected) > 1:
            index = random.choice(selected)
            neighbor.selected[index] = False

        elif move == 2 and len(selected) > 0 and len(unselected) > 0:
            remove_index = random.choice(selected)
            add_index = random.choice(unselected)

            neighbor.selected[remove_index] = False
            neighbor.selected[add_index] = True

        neighbor.repair()
        return neighbor


class SimulatedAnnealing:
    def __init__(self, max_iterations, initial_temperature, cooling_rate):
        self.max_iterations = max_iterations
        self.initial_temperature = initial_temperature
        self.cooling_rate = cooling_rate

    def solve(self, instance, lambd, run, seed):
        random.seed(seed)
        start_time = time.time()

        current = Solution.random_solution(len(instance.candidates))
        current_cost = FitnessEvaluator.evaluate(current, instance, lambd)

        best = current.copy()
        best_cost = current_cost

        temperature = self.initial_temperature

        for i in range(self.max_iterations):
            neighbor = self.make_neighbor(current)
            neighbor_cost = FitnessEvaluator.evaluate(neighbor, instance, lambd)

            delta = neighbor_cost.total_cost - current_cost.total_cost

            if delta < 0:
                accept = True
            else:
                probability = math.exp(-delta / temperature)
                accept = random.random() < probability

            if accept:
                current = neighbor
                current_cost = neighbor_cost

                if current_cost.total_cost < best_cost.total_cost:
                    best = current.copy()
                    best_cost = current_cost

            temperature = temperature * self.cooling_rate

            if temperature < 0.000001:
                break

        runtime_ms = (time.time() - start_time) * 1000

        return Result(
            "Simulated Annealing",
            lambd,
            run,
            best_cost,
            runtime_ms,
            best,
            "SA T0=" + str(self.initial_temperature) + " alpha=" + str(self.cooling_rate)
        )

    def make_neighbor(self, solution):
        neighbor = solution.copy()

        selected = []
        unselected = []

        for i in range(len(neighbor.selected)):
            if neighbor.selected[i]:
                selected.append(i)
            else:
                unselected.append(i)

        move = random.randint(0, 2)

        if move == 0 and len(unselected) > 0:
            index = random.choice(unselected)
            neighbor.selected[index] = True

        elif move == 1 and len(selected) > 1:
            index = random.choice(selected)
            neighbor.selected[index] = False

        elif move == 2 and len(selected) > 0 and len(unselected) > 0:
            remove_index = random.choice(selected)
            add_index = random.choice(unselected)

            neighbor.selected[remove_index] = False
            neighbor.selected[add_index] = True

        neighbor.repair()
        return neighbor


class ExperimentRunner:
    def __init__(self, instance):
        self.instance = instance
        self.all_results = []

    def run_baseline_experiments(self):
        lambdas = [1, 10, 50, 100]
        runs = 10

        for lambd in lambdas:
            for run in range(1, runs + 1):
                seed = 42 + run * 1000 + int(lambd)

                hc = HillClimbing(500, 25)
                hc_result = hc.solve(self.instance, lambd, run, seed)
                hc_result.parameter_label = "baseline"
                self.all_results.append(hc_result)

                sa = SimulatedAnnealing(500, 1000, 0.95)
                sa_result = sa.solve(self.instance, lambd, run, seed)
                sa_result.parameter_label = "baseline"
                self.all_results.append(sa_result)

    def run_parameter_tuning(self):
        lambd = 50
        runs = 5

        hc_iterations = [250, 500, 1000]
        cooling_rates = [0.90, 0.95, 0.99]

        for run in range(1, runs + 1):
            seed = 9000 + run

            for iterations in hc_iterations:
                hc = HillClimbing(iterations, 25)
                result = hc.solve(self.instance, lambd, run, seed)
                result.parameter_label = "HC iterations=" + str(iterations)
                self.all_results.append(result)

            for alpha in cooling_rates:
                sa = SimulatedAnnealing(500, 1000, alpha)
                result = sa.solve(self.instance, lambd, run, seed)
                result.parameter_label = "SA alpha=" + str(alpha)
                self.all_results.append(result)

    def filter_results(self, algorithm, lambd, parameter_label):
        filtered = []

        for r in self.all_results:
            if r.algorithm_name == algorithm and r.lambd == lambd and r.parameter_label == parameter_label:
                filtered.append(r)

        return filtered

    def mean_cost(self, results):
        total = 0

        for r in results:
            total += r.cost_data.total_cost

        return total / len(results)

    def variance_cost(self, results):
        mean = self.mean_cost(results)
        total = 0

        for r in results:
            diff = r.cost_data.total_cost - mean
            total += diff * diff

        if len(results) <= 1:
            return 0

        return total / (len(results) - 1)

    def mean_runtime(self, results):
        total = 0

        for r in results:
            total += r.runtime_ms

        return total / len(results)

    def mean_hospitals(self, results):
        total = 0

        for r in results:
            total += r.cost_data.number_of_hospitals

        return total / len(results)

    def mean_distance(self, results):
        total = 0

        for r in results:
            total += r.cost_data.average_weighted_distance

        return total / len(results)

    def best_result(self, results):
        best = results[0]

        for r in results:
            if r.cost_data.total_cost < best.cost_data.total_cost:
                best = r

        return best

    def print_summary(self):
        algorithms = ["Hill Climbing", "Simulated Annealing"]
        lambdas = [1, 10, 50, 100]

        for algorithm in algorithms:
            for lambd in lambdas:
                filtered = self.filter_results(algorithm, lambd, "baseline")

                if len(filtered) > 0:
                    print("==================================")
                    print("Algorithm:", algorithm)
                    print("Lambda:", lambd)
                    print("Mean Cost: %.4f" % self.mean_cost(filtered))
                    print("Variance Cost: %.4f" % self.variance_cost(filtered))
                    print("Mean Runtime ms: %.4f" % self.mean_runtime(filtered))
                    print("Mean Hospitals: %.2f" % self.mean_hospitals(filtered))
                    print("Mean Avg Distance: %.4f" % self.mean_distance(filtered))

                    best = self.best_result(filtered)
                    print("Best selected hospital indexes:")
                    print(best.solution.selected_hospitals_indexes())

    def write_all_results_csv(self, file_name):
        with open(file_name, "w", newline="") as file:
            writer = csv.writer(file)

            writer.writerow([
                "algorithm",
                "lambda",
                "run",
                "total_cost",
                "travel_cost",
                "hospital_cost",
                "num_hospitals",
                "avg_weighted_distance",
                "runtime_ms",
                "runtime_seconds",
                "parameter_label",
                "selected_hospitals"
            ])

            for r in self.all_results:
                writer.writerow([
                    r.algorithm_name,
                    r.lambd,
                    r.run,
                    "%.4f" % r.cost_data.total_cost,
                    "%.4f" % r.cost_data.travel_cost,
                    "%.4f" % r.cost_data.hospital_cost,
                    r.cost_data.number_of_hospitals,
                    "%.4f" % r.cost_data.average_weighted_distance,
                    "%.4f" % r.runtime_ms,
                    "%.6f" % (r.runtime_ms / 1000),
                    r.parameter_label,
                    r.solution.selected_hospitals_indexes()
                ])

    def write_summary_csv(self, file_name):
        with open(file_name, "w", newline="") as file:
            writer = csv.writer(file)

            writer.writerow([
                "algorithm",
                "lambda",
                "mean_cost",
                "variance_cost",
                "mean_runtime_ms",
                "mean_runtime_seconds",
                "mean_hospitals",
                "mean_avg_distance"
            ])

            algorithms = ["Hill Climbing", "Simulated Annealing"]
            lambdas = [1, 10, 50, 100]

            for algorithm in algorithms:
                for lambd in lambdas:
                    filtered = self.filter_results(algorithm, lambd, "baseline")

                    if len(filtered) > 0:
                        mean_runtime_ms = self.mean_runtime(filtered)

                        writer.writerow([
                            algorithm,
                            lambd,
                            "%.4f" % self.mean_cost(filtered),
                            "%.4f" % self.variance_cost(filtered),
                            "%.4f" % mean_runtime_ms,
                            "%.6f" % (mean_runtime_ms / 1000),
                            "%.2f" % self.mean_hospitals(filtered),
                            "%.4f" % self.mean_distance(filtered)
                        ])


def plot_solution(instance, solution):
    population_x = []
    population_y = []

    for point in instance.population:
        population_x.append(point.x)
        population_y.append(point.y)

    candidate_x = []
    candidate_y = []

    for point in instance.candidates:
        candidate_x.append(point.x)
        candidate_y.append(point.y)

    hospital_x = []
    hospital_y = []

    for i in range(len(solution.selected)):
        if solution.selected[i]:
            hospital = instance.candidates[i]
            hospital_x.append(hospital.x)
            hospital_y.append(hospital.y)

    plt.figure(figsize=(8, 6))

    plt.scatter(population_x, population_y, label="Population")
    plt.scatter(candidate_x, candidate_y, marker="x", label="Candidates")
    plt.scatter(hospital_x, hospital_y, marker="*", s=200, label="Hospitals")

    plt.title("Hospital Optimization - Best Simulated Annealing Solution")
    plt.xlabel("X")
    plt.ylabel("Y")
    plt.legend()
    plt.grid(True)

    plt.savefig("solution_visualization.png")
    plt.show()


def main():
    number_of_population_points = 100
    number_of_candidate_locations = 100
    seed = 42

    instance = ProblemInstance(
        number_of_population_points,
        number_of_candidate_locations,
        seed
    )

    print("ENCS3340 Project #1")
    print("Optimizing Hospital Locations Using Search and Optimization Algorithms")
    print("Population points:", number_of_population_points)
    print("Candidate hospital locations:", number_of_candidate_locations)
    print("Coordinates range: [0,100] x [0,100]")
    print("Weights range: [1,10]")
    print("Distance metric: Euclidean distance")
    print()

    runner = ExperimentRunner(instance)

    runner.run_baseline_experiments()
    runner.run_parameter_tuning()

    runner.print_summary()

    best_results = runner.filter_results(
        "Simulated Annealing",
        100,
        "baseline"
    )

    best_solution = runner.best_result(best_results)

    plot_solution(
        instance,
        best_solution.solution
    )

    runner.write_all_results_csv("all_results.csv")
    runner.write_summary_csv("summary_results.csv")

    print()
    print("Project finished successfully.")
    print("Created files:")
    print("all_results.csv")
    print("summary_results.csv")
    print("solution_visualization.png")


if __name__ == "__main__":
    main()