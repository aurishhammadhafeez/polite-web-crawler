from polite_crawler.links import extract_links


def test_extract_links_resolves_relative_urls_and_removes_fragments():
    body = "<a href='/one#section'>one</a><a href='/one'>duplicate</a><a href='https://other.test/two'>two</a>"

    assert extract_links(body, "https://example.test/root") == [
        "https://example.test/one",
        "https://other.test/two",
    ]
