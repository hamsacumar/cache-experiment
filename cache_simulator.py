import re
import sys
import statistics
from collections import OrderedDict, Counter

TRACE = sys.argv[1] if len(sys.argv) > 1 else "matrix/pinatrace.out"
REPORT = "cache_analysis_report.txt"

CACHE_SIZE = 32 * 1024
LINE_SIZE = 64

ASSOCIATIVITIES = [1, 2, 4, 8, 16]

# extracts memory information from a Pin trace line
def read_address(line):
    match = re.search(r":\s*([RW])\s+(0x[0-9a-fA-F]+)", line)

    if match:
        return match.group(1), int(match.group(2), 16)

    return None

# reads the entire trace file and counts valid memory references
def count_trace():
    count = 0

    with open(TRACE) as f:
        for line in f:
            if read_address(line):
                count += 1

    return count

# uses it to track the most recent access position of each memory block
class Fenwick:
    def __init__(self, n):
        self.tree = [0] * (n + 1)

    # updates a position in the tree.
    def update(self, i, value):
        while i < len(self.tree):
            self.tree[i] += value
            i += i & -i

    # returns the sum of all active positions up to position i
    def prefix(self, i):
        result = 0

        while i > 0:
            result += self.tree[i]
            i -= i & -i

        return result

def simulate(ways, total_accesses):
    sets = CACHE_SIZE // (LINE_SIZE * ways)

    cache = [OrderedDict() for _ in range(sets)]

    hits = 0
    misses = 0
    read_count = 0
    write_count = 0

    fenwick = Fenwick(total_accesses)
    last_seen = {}
    active = 0

    reuse_histogram = Counter()
    cold_references = 0

    # Use consecutive indices for valid memory references.
    index = 0

    with open(TRACE) as f:
        for line in f:

            item = read_address(line)

            if item is None:
                continue

            index += 1

            operation, address = item

            if operation == "R":
                read_count += 1
            else:
                write_count += 1

            block = address // LINE_SIZE
            set_index = block % sets

            # Global reuse distance.
            if block in last_seen:
                previous = last_seen[block]

                distance = active - fenwick.prefix(previous)
                reuse_histogram[distance] += 1

                fenwick.update(previous, -1)
                active -= 1

            else:
                cold_references += 1

            fenwick.update(index, 1)
            active += 1
            last_seen[block] = index

            # Set-associative LRU simulation.
            current_set = cache[set_index]

            if block in current_set:
                hits += 1
                current_set.move_to_end(block)

            else:
                misses += 1

                if len(current_set) >= ways:
                    current_set.popitem(last=False)

                current_set[block] = True

    total = hits + misses
    miss_rate = misses / total * 100 if total else 0

    return {
        "ways": ways,
        "sets": sets,
        "hits": hits,
        "misses": misses,
        "miss_rate": miss_rate,
        "reads": read_count,
        "writes": write_count,
        "cold": cold_references,
        "histogram": reuse_histogram
    }

def analyze_reuse(histogram, report):
    if not histogram:
        report.write("\nNo reuse events found.\n")
        return

    total = sum(histogram.values())

    distances = []

    for distance, frequency in sorted(histogram.items()):
        distances.extend([distance] * frequency)

    below_512 = sum(
        count for distance, count in histogram.items()
        if distance < 512
    )

    above_512 = sum(
        count for distance, count in histogram.items()
        if distance >= 512
    )

    report.write("\n===== REUSE DISTANCE ANALYSIS =====\n")

    report.write(f"Total reuse events: {total}\n")
    report.write(f"Minimum distance: {min(distances)}\n")
    report.write(f"Maximum distance: {max(distances)}\n")
    report.write(
        f"Mean distance: {statistics.mean(distances):.2f}\n"
    )
    report.write(
        f"Median distance: {statistics.median(distances)}\n"
    )

    percentile_index = int(0.90 * (total - 1))

    report.write(
        f"90th percentile: {distances[percentile_index]}\n"
    )

    report.write(
        f"Reuse distance < 512: {below_512 / total * 100:.2f}%\n"
    )

    report.write(
        f"Reuse distance >= 512: {above_512 / total * 100:.2f}%\n"
    )

def main():

    print("Counting memory references...")

    total = count_trace()

    print("Total memory references:", total)
    print("Running cache simulations...")

    with open(REPORT, "w") as report:

        report.write("========================================\n")
        report.write("       CACHE ANALYSIS EXPERIMENT\n")
        report.write("========================================\n\n")

        report.write(f"Trace file: {TRACE}\n")
        report.write(f"Cache size: {CACHE_SIZE} bytes\n")
        report.write(f"Cache line size: {LINE_SIZE} bytes\n")
        report.write(f"Total cache lines: {CACHE_SIZE // LINE_SIZE}\n")
        report.write(f"Total memory references: {total}\n")

        for ways in ASSOCIATIVITIES:

            result = simulate(ways, total)

            report.write("\n\n")
            report.write("========================================\n")
            report.write(f"ASSOCIATIVITY: {ways}-WAY\n")
            report.write("========================================\n")

            report.write(f"Number of sets: {result['sets']}\n")
            report.write(f"Cache hits: {result['hits']}\n")
            report.write(f"Cache misses: {result['misses']}\n")
            report.write(f"Miss rate: {result['miss_rate']:.2f}%\n")
            report.write(f"Read references: {result['reads']}\n")
            report.write(f"Write references: {result['writes']}\n")
            report.write(f"Cold references: {result['cold']}\n")

            report.write("\n----- REUSE DISTANCE HISTOGRAM -----\n")

            for distance, frequency in sorted(
                result["histogram"].items()
            ):
                report.write(
                    f"Distance {distance}: {frequency}\n"
                )

            analyze_reuse(result["histogram"], report)

            print(
                f"{ways}-way: "
                f"Hits={result['hits']}, "
                f"Misses={result['misses']}, "
                f"Miss rate={result['miss_rate']:.2f}%"
            )

    print("\n========================================")
    print("Analysis completed!")
    print("Report saved as:", REPORT)
    print("========================================")


if __name__ == "__main__":
    main()
