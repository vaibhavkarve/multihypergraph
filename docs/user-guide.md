# User guide

## Install

`multihypergraph` needs Python 3.11 or newer, and has no other dependencies.

```shell
python3 -m pip install multihypergraph
```

## Write a graph

A graph is a string. Each character is a vertex, and commas separate the edges. An edge is
one or more vertices, in any order.

<figure class="fig">
--8<-- "docs/assets/figures/kinds-of-edges.svg"
<figcaption><strong>Figure 1.</strong> The kinds of edges, and the string for each. One graph can mix them all.</figcaption>
</figure>

- An edge can have any number of vertices. With three or more, it is a **hyper-edge**.
- An edge can occur more than once. Then it is a **multi-edge**.
- A vertex can occur more than once in an edge. An edge such as `aa` is a **loop**. An edge
  such as `aab` is a **collapsed edge**.
- A vertex on its own is an edge too. So `a` is a graph with one vertex.

`graph` checks a string. An empty edge, or a vertex that is a space, `~` or `|`, raises an
`AssertionError`.

```pycon
>>> from multihypergraph.objects import Graph, edge, edges, graph, vertices
>>> g: Graph = graph("abc,ab,ab")
>>> sorted(vertices(g))
['a', 'b', 'c']
```

`edges` counts each edge. The order of the vertices in an edge does not matter.

```pycon
>>> edges(g)[edge("ab")]
2
>>> edges(g)[edge("ba")]
2
>>> edges(g) == edges(graph("ba,cab,ab"))
True
```

Two strings can describe the same graph, so compare their `edges` and not the strings.

## Find a graph in another

A **vertexmap** sends each vertex of one graph to a vertex of another. It is a dictionary. A
**morphism** is a vertexmap that sends different vertices to different vertices, and edges to
edges. It ignores how many times an edge occurs.

`subgraph(g, h)` looks for a morphism from `g` to `h` for which `h` also has each edge often
enough.

<figure class="fig">
--8<-- "docs/assets/figures/subgraph.svg"
<figcaption><strong>Figure 2.</strong> The first graph is a subgraph of the second. The arrows are the morphism.</figcaption>
</figure>

```pycon
>>> from multihypergraph.morphisms import Morphism, isomorphism, subgraph
>>> m: Morphism = subgraph(graph("aa,ab,bc"), graph("xx,xy,yz,zw"))
>>> sorted(m.items())
[('a', 'x'), ('b', 'y'), ('c', 'z')]
```

If there is no such morphism, then the result is empty. An empty result counts as false.

```pycon
>>> subgraph(graph("ab,ab"), graph("xy"))
{}
```

If there are several, then `subgraph` returns one of them. Which one can change from run to
run.

## Compare two graphs

Two graphs are **isomorphic** if they are the same up to the names of their vertices.
`isomorphism` returns the renaming, or an empty morphism if there is none.

```pycon
>>> bool(isomorphism(graph("ab,bc,ca"), graph("xy,yz,zx")))
True
>>> bool(isomorphism(graph("ab,bc,ca"), graph("xyz")))
False
```

The searches try every map between the vertices. This is fast for a few vertices, but the
time grows quickly with more.

## Check or list maps

To check a map of your own, use `is_vertexmap`, `is_injective` or `is_morphism`. Each
returns `True`, or the first reason why the check fails.

```pycon
>>> from multihypergraph.morphisms import generate_vertexmaps, is_morphism
>>> from multihypergraph.objects import Vertex, vertex
>>> swap: dict[Vertex, Vertex] = {vertex("a"): vertex("b"), vertex("b"): vertex("a")}
>>> is_morphism(swap, graph("ab"))
True
>>> is_morphism(swap, graph("ab,a"))
UnmatchedEdge(edge=FrozenCounter({'a': 1}), image=FrozenCounter({'b': 1}))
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
