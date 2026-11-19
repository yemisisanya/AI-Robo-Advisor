"""Task 1 content loads and every live example runs."""

from app.core.learn import load_topics, topic_with_examples


def test_topics_load_in_order():
    topics = list(load_topics().values())
    assert topics[0].id == "what-is-an-etf"
    assert all(t.title and t.summary and t.body for t in topics)


def test_live_examples_run(data):
    for topic_id in load_topics():
        t = topic_with_examples(data, topic_id)
        assert isinstance(t["live_examples"], list)
    assert topic_with_examples(data, "currency-hedging")["live_examples"]


def test_unknown_topic(data):
    assert topic_with_examples(data, "nope") is None
