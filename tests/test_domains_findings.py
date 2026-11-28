import json
import unittest

from mailtea import Mailtea
from mailtea._transport import HttpResponse


def fake_transport(responses):
    calls = []
    queue = list(responses)

    def transport(method, url, headers, body):
        calls.append({"method": method, "url": url, "headers": headers, "body": body})
        spec = queue.pop(0) if queue else {"status": 200, "json": {}}
        return HttpResponse(spec.get("status", 200), {"x-request-id": "req_1"}, json.dumps(spec.get("json", {})))

    transport.calls = calls
    return transport


DOMAIN = {
    "object": "domain",
    "id": "dom_1",
    "status": "pending",
    "records": [
        {
            "record": "Ownership",
            "type": "TXT",
            "name": "_mailtea.news.example.com",
            "value": "mailtea-verify=abc",
            "status": "pending",
            "found_value": None,
            "next_step": "Add this TXT record at your DNS provider.",
        },
        {
            "record": "DMARC",
            "type": "TXT",
            "name": "_dmarc.news.example.com",
            "value": "v=DMARC1; p=none;",
            "purpose": "dmarc",
            "status": "verified",
            "found_value": "v=DMARC1; p=quarantine;",
            "next_step": None,
        },
    ],
}


class DomainsFindingsTest(unittest.TestCase):
    def test_get_returns_found_value_and_next_step_on_every_record(self):
        transport = fake_transport([{"json": DOMAIN}])
        client = Mailtea("mt_pat_test", base_url="https://api.mailtea.app", transport=transport)
        domain = client.domains.get("dom_1", publication_id="pub_1")
        first, last = domain["records"]
        self.assertIsNone(first["found_value"])
        self.assertEqual(first["next_step"], "Add this TXT record at your DNS provider.")
        self.assertEqual(last["record"], "DMARC")
        self.assertEqual(last["purpose"], "dmarc")
        self.assertEqual(last["found_value"], "v=DMARC1; p=quarantine;")
        self.assertIsNone(last["next_step"])


if __name__ == "__main__":
    unittest.main()
