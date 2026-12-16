"""Vector maths used by the exercises and by the search engine (pure Python)."""
import math


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def norm(a):
    return math.sqrt(dot(a, a))


def cosine(a, b):
    na, nb = norm(a), norm(b)
    if na == 0 or nb == 0:
        return 0.0  # zero vector (no known concepts) -> no similarity
    return dot(a, b) / (na * nb)


def euclidean(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def normalise(a):
    n = norm(a)
    return [x / n for x in a] if n else list(a)
