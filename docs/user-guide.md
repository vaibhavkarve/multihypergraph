# User guide

## Install

`multihypergraph` needs Python 3.11 or newer, and has no other dependencies.

```shell
python3 -m pip install multihypergraph
```

## Write a graph

A graph is a collection of edges, and an edge is one or more vertices, in any order. A vertex
is an integer or a single character. All vertices of a graph have the same type.

With characters, you can write a graph as a string, with commas between the edges.

<figure class="fig">
--8<-- "docs/assets/figures/kinds-of-edges.svg"
<figcaption><strong>Figure 1.</strong> The kinds of edges, and the string for each. One graph can mix them all.</figcaption>
</figure>

- An edge can have any number of vertices. With three or more, it is a **hyper-edge**.
- An edge can occur more than once. Then it is a **multi-edge**.
- A vertex can occur more than once in an edge. An edge such as `aa` is a **loop**. An edge
  such as `aab` is a **collapsed edge**.
- A vertex on its own is an edge too. So `a` is a graph with one vertex.

`graph` checks what you give it. An empty edge, or a vertex that is a space, `~` or `|`,
raises an `AssertionError`.

```pycon
>>> from multihypergraph.objects import Graph, edge, graph, vertices
>>> g: Graph[str] = graph("abc,ab,ab")
>>> sorted(vertices(g))
['a', 'b', 'c']
```

With integers, give the edges as lists.

```pycon
>>> h: Graph[int] = graph([[1, 2, 12], [1, 2], [2, 1]])
>>> h
graph([[1, 2], [1, 2], [1, 2, 12]])
>>> sorted(vertices(h))
[1, 2, 12]
```

A graph counts each edge, so it is a `collections.Counter` of edges. The order of the edges,
and of the vertices in an edge, does not matter.

```pycon
>>> g[edge("ab")]
2
>>> g == graph("ba,cab,ab")
True
>>> str(graph("ba,cab,ab"))
'ab,ab,abc'
```

## Draw a graph

`plot` draws a graph. A notebook shows the picture by itself. Elsewhere, save the picture as an
SVG file.

```pycon
>>> from multihypergraph.plotting import Plot, plot
>>> picture: Plot = plot(graph("abc,ab,ab,ac,cc"))
>>> picture.svg.startswith("<svg")
True
```

```text
picture.save("graph.svg")
```

<figure class="fig">
--8<-- "docs/assets/figures/plot.svg"
<figcaption><strong>Figure 2.</strong> The picture of <code>abc,ab,ab,ac,cc</code>.</figcaption>
</figure>

- A hyper-edge is a tinted region around its vertices. A repeated hyper-edge has one outline
  for each copy.
- An edge with two vertices is a line. Repeated edges are curves side by side.
- A loop is a circle with the vertex on its circumference.
- In a collapsed edge such as `aab` or `aaa`, the vertex `a` has a tinted loop. The loop has
  one small dot for each extra time that `a` occurs in the edge.
- An edge of one vertex, `a`, is a tinted loop with the vertex on its circumference. A
  vertex that is in no other edge shows one copy of `a` as the dot alone.

Each copy of a repeated edge is drawn. To draw a repeated edge once, with a label such as
`×4`, pass `repeats=Repeats.LABELED`.

```pycon
>>> from multihypergraph.plotting import Repeats
>>> labeled: Plot = plot(graph("ab,ab,ab,ab"), repeats=Repeats.LABELED)
```

<figure class="fig">
--8<-- "docs/assets/figures/plot-labeled.svg"
<figcaption><strong>Figure 3.</strong> The picture of <code>abc,ab,ab,ac,cc</code> with labeled repeats.</figcaption>
</figure>

### The list of edges

Under each picture, the edges of the graph are listed in *exponent notation*:

- An edge that occurs once is written as its vertices, such as `ab`.
- An edge that occurs more than once is written once, in parentheses. The exponent is the
  number of copies. So `ab,ab` is listed as (ab)², and `abc,ab,ab,ac,cc` as (ab)², abc,
  ac, cc.
- A vertex that repeats inside an edge gets no exponent. The edge `aaaa` is listed as
  `aaaa`, and two copies of that edge are listed as (aaaa)².
- With integer vertices, an edge already has parentheses, so two copies of the edge of 1
  and 2 are listed as (1,2)².

The same graph always gives the same picture.

## Find a graph in another

A **vertexmap** sends each vertex of one graph to a vertex of another. It is a dictionary. A
**morphism** is a vertexmap that sends different vertices to different vertices, and edges to
edges. It ignores how many times an edge occurs.

`subgraph(g, h)` looks for a morphism from `g` to `h` for which `h` also has each edge often
enough.

<figure class="fig">
--8<-- "docs/assets/figures/subgraph.svg"
<figcaption><strong>Figure 4.</strong> The first graph is a subgraph of the second. The arrows are the morphism.</figcaption>
</figure>

```pycon
>>> from multihypergraph.morphisms import Morphism, isomorphism, subgraph
>>> m: Morphism[str] = subgraph(graph("aa,ab,bc"), graph("xx,xy,yz,zw"))
>>> sorted(m.items())
[('a', 'x'), ('b', 'y'), ('c', 'z')]
```

If there is no such morphism, then the result is empty. An empty result counts as false.

```pycon
>>> subgraph(graph("ab,ab"), graph("xy"))
{}
```

If there are several, then `subgraph` returns one of them. Which one can change from run to
run. `subgraphs` lists them all.

```pycon
>>> from multihypergraph.morphisms import subgraphs
>>> len(list(subgraphs(graph([[1, 2]]), graph([[3, 4], [4, 5]]))))
4
```

## Compare two graphs

Two graphs are **isomorphic** if they are the same up to the names of their vertices.
`isomorphism` returns the renaming, or an empty morphism if there is none.

```pycon
>>> bool(isomorphism(graph("ab,bc,ca"), graph("xy,yz,zx")))
True
>>> bool(isomorphism(graph("ab,bc,ca"), graph("xyz")))
False
```

## Group graphs by class

`canonical_form` renames the vertices of a graph to `0`, `1`, `2` and so on. Two graphs are
isomorphic exactly when their canonical forms are equal.

```pycon
>>> from multihypergraph.canonical import canonical_form
>>> canonical_form(graph("ab,bc")) == canonical_form(graph("xz,yz"))
True
>>> str(canonical_form(graph("ab,bc")))
'(0,2),(1,2)'
```

So you can group many graphs without comparing them in pairs. Use each canonical form as the
key of a dictionary.

```pycon
>>> from multihypergraph.objects import Graph
>>> classes: dict[Graph[int], list[str]] = {}
>>> for text in ["ab,bc", "aa,ab", "xz,yz", "pq,qq"]:
...     classes.setdefault(canonical_form(graph(text)), []).append(text)
>>> list(classes.values())
[['ab,bc', 'xz,yz'], ['aa,ab', 'pq,qq']]
```

A later version may choose a different canonical form. So don't store a canonical form and
compare it with one from another version.

The searches for a subgraph try every map between the vertices. This is fast for a few
vertices, but the time grows quickly with more. `isomorphism` and `canonical_form` don't try
every map, so they also work for graphs with many vertices.

## Check or list maps

To check a map of your own, use `is_vertexmap`, `is_injective` or `is_morphism`. Each
returns `True`, or the first reason why the check fails.

```pycon
>>> from multihypergraph.morphisms import generate_vertexmaps, is_morphism
>>> swap: dict[str, str] = {"a": "b", "b": "a"}
>>> is_morphism(swap, graph("ab"))
True
>>> is_morphism(swap, graph("ab,a"))
UnmatchedEdge(edge=edge('a'), image=edge('b'))
```

Here, the edge `a` goes to `b`, which is not an edge of the graph. A reason counts as false,
so you can use a check in an `if` statement.

| Reason | What is wrong | Returned by |
| --- | --- | --- |
| `MissingVertex` | A vertex of the first graph is not mapped | `is_vertexmap`, `is_morphism` |
| `UnknownVertex` | A key is not a vertex of the first graph | `is_vertexmap`, `is_morphism` |
| `UnknownImage` | A value is not a vertex of the second graph | `is_vertexmap`, `is_morphism` |
| `SharedImage` | Two vertices are mapped to the same one | `is_injective`, `is_morphism` |
| `UnmatchedEdge` | An edge is not mapped to an edge | `is_morphism` |

`generate_vertexmaps` lists the maps between two graphs. By default, it lists only the maps
that send different vertices to different vertices.

```pycon
>>> len(list(generate_vertexmaps(graph("ab"), graph("xyz"))))
6
>>> len(list(generate_vertexmaps(graph("ab"), graph("xyz"), injective=False)))
9
```
