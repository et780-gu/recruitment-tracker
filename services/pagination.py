"""Pure pagination helpers for Discover."""
PAGE_SIZE = 40

def page_bounds(total, requested=1):
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    current = max(1, min(requested, pages))
    start = (current - 1) * PAGE_SIZE
    return current, pages, start, min(start + PAGE_SIZE, total)

def page_numbers(current, pages):
    if pages <= 7:
        return list(range(1, pages + 1))
    visible = sorted({1, pages, *range(max(2, current - 1), min(pages, current + 2))})
    output = []
    for number in visible:
        if output and number - output[-1] > 1:
            output.append(None)
        output.append(number)
    return output
