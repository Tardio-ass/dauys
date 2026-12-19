from backend.codes import commitment, generate_codes, hash_code
from backend.verifier import verify_protocol


def make_protocol():
    codes, hashes = generate_codes("P1", 3)
    ballots = [
        {"code_hash": hashes[0], "option": "A", "invoice_id": "i1", "txid": "t1", "status": "confirmed"},
        {"code_hash": hashes[1], "option": "B", "invoice_id": "i2", "txid": "t2", "status": "confirmed"},
    ]
    return codes, {"options": ["A", "B"], "code_hashes": hashes, "commitment": commitment(hashes),
                   "ballots": ballots, "tally": {"A": 1, "B": 1}}


def test_valid_protocol():
    _, p = make_protocol()
    res = verify_protocol(p)
    assert res["valid"] is True, res
    assert res["duplicates"] == []


def test_same_code_counted_twice_is_detected():
    _, p = make_protocol()
    p["ballots"].append(dict(p["ballots"][0], invoice_id="i3", txid="t3"))
    p["tally"] = {"A": 2, "B": 1}
    res = verify_protocol(p)
    assert res["valid"] is False
    assert res["duplicates"] == [p["ballots"][0]["code_hash"]]


def test_code_added_after_publication_is_detected():
    _, p = make_protocol()
    fake = hash_code("P1", "FAKE-CODE-0000")
    p["code_hashes"].append(fake)  # commitment was published before, so it no longer matches
    p["ballots"].append({"code_hash": fake, "option": "A", "invoice_id": "i9", "txid": "t9", "status": "confirmed"})
    p["tally"] = {"A": 2, "B": 1}
    res = verify_protocol(p)
    assert res["valid"] is False
    assert res["commitment_match"] is False


def test_unknown_code_and_wrong_tally_are_detected():
    _, p = make_protocol()
    p["ballots"].append({"code_hash": "f" * 64, "option": "B", "invoice_id": "i4", "txid": "t4", "status": "confirmed"})
    res = verify_protocol(p)  # tally still claims B=1
    assert res["valid"] is False
    assert res["unknown_codes"] == ["f" * 64]
    assert res["tally_match"] is False


def test_ballot_without_payment_is_detected():
    _, p = make_protocol()
    p["ballots"][1]["txid"] = None
    assert verify_protocol(p)["missing_payment"] == ["i2"]


def test_code_hash_is_bound_to_poll_and_case_insensitive():
    assert hash_code("P1", "abcd-efgh-jkmn") == hash_code("P1", "ABCDEFGHJKMN")
    assert hash_code("P1", "ABCD-EFGH-JKMN") != hash_code("P2", "ABCD-EFGH-JKMN")
