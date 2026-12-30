import pytest
from fastapi import Query
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

import logiclayer as ll


class SearchModule(ll.LogicLayerModule):
    @ll.route("GET", "/search")
    def search(self, q: list[str] = Query(...), page: int = 1):
        return {"q": q, "page": page}

    @ll.route("GET", "/literal")
    def literal(self, q: list[str] = Query(alias="q[]")):
        return q


@pytest.mark.parametrize(
    "query, expected",
    [
        ("q=a&q=b", ["a", "b"]),
        ("q[]=a&q[]=b", ["a", "b"]),
        ("q%5B%5D=&q%5B%5D=a%2Bb&q%5B%5D=a%2Bb", ["", "a+b", "a+b"]),
        ("q[2]=c&q[0]=a&q[1]=b", ["a", "b", "c"]),
        ("q[10]=d&q[2]=b&q[02]=c&q[0]=a", ["a", "b", "c", "d"]),
        ("q[2]=d&q=a&q[]=b&q[0]=c", ["a", "b", "c", "d"]),
        ("q=a&q[x]=b&q[-1]=c&q[0][]=d&qq[]=e&page[]=9", ["a"]),
    ],
)
def test_module_list_query(layer, query, expected):
    layer.add_module("/items", SearchModule())
    with TestClient(layer) as client:
        response = client.get(f"/items/search?{query}")

    assert response.status_code == 200, response.text
    assert response.json() == {"q": expected, "page": 1}


def test_module_keeps_literal_bracket_alias(layer):
    layer.add_module("/items", SearchModule())
    with TestClient(layer) as client:
        response = client.get("/items/literal?q[]=a&q[]=b&q[][]=c&q[][2]=d")

    assert response.json() == ["a", "b"]


def test_module_keeps_explicit_route_class(layer):
    layer.add_module("/items", SearchModule(route_class=APIRoute))
    with TestClient(layer) as client:
        response = client.get("/items/search?q[]=a")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "q"]
