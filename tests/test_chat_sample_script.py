from scripts.chat_rag_samples import SAMPLE_CONVERSATIONS


def test_six_chat_samples_include_reported_failures_and_follow_up():
    flattened = [message for conversation in SAMPLE_CONVERSATIONS for message in conversation]
    assert len(flattened) == 6
    assert flattened[0] == "Tôi cao 1m70 nặng 65kg muốn tìm áo sơ mi đi làm"
    assert flattened[1] == "mua cho nam"
    assert flattened[2] == "Cao 1m60 nặng 50kg tìm đầm công sở"
