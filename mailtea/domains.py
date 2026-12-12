from __future__ import annotations

from typing import Any, Callable, Dict, Optional
from urllib.parse import quote

from ._resource import body as _body, query as _query

RequestFn = Callable[..., Any]


class Domains:
    """The ``domains`` resource (email/site sending domains). Access via
    ``mailtea.domains``.

    Scoped to a publication — pass ``publication_id``. Register a domain, add the
    returned DNS ``records``, then :meth:`verify` it before sending from it.
    Every method accepts the payload as a wire-format dict, as keyword
    arguments, or both. Pass ``region`` (fixed at creation), ``tls`` and
    ``tracking_subdomain`` to :meth:`create`; :meth:`list` filters on ``region``
    and ``status``. On Mailtea Cloud, a ``region`` other than the default (US
    West) needs a paid plan: a free team gets 402 ``region_requires_paid_plan``.

    ``update(id, tracking_subdomain=None)`` removes a tracking subdomain: the
    domain's links go back to being served from the Mailtea host, and links in
    mail already sent point at the old hostname and stop resolving. The
    ``None`` reaches the wire as an explicit ``null``, so omitting the key
    (leave it alone) and passing ``None`` (remove it) are different requests.
    An empty string is not a third spelling of either — it is refused with
    ``tracking_subdomain_invalid``. ``None`` is an update-only value; a create
    has nothing to clear.
    """

    def __init__(self, request: RequestFn) -> None:
        self._request = request
        #: Tracking sub-domains (CNAME) under a domain.
        self.tracking = TrackingDomains(request)
        #: Domain claims — take a domain back from another publication.
        self.claims = DomainClaims(request)

    def create(self, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        """Register a domain. The response ``records`` lists the DNS records to add.

        Each record has ``found_value`` and ``next_step``; see :meth:`get`.
        """
        return self._request("POST", "/v1/domains", _body(params, kwargs))

    def list(self, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        return self._request("GET", "/v1/domains" + _query(_body(params, kwargs)))

    def get(self, id: str, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        """Retrieve a domain, including its DNS ``records``.

        Each record carries ``found_value`` (what Mailtea last found in DNS for
        it, or ``None`` when it has not looked or found nothing) and
        ``next_step`` (one plain sentence on what to do next, or ``None`` when
        nothing is needed). When the domain is not verified, read ``next_step``
        and relay it. An email domain Mailtea has checked also gets a ``DMARC``
        record (``purpose`` ``"dmarc"``) as the LAST entry: a recommendation,
        ``"verified"`` when a DMARC record already exists and ``"recommended"``
        (never ``"pending"``) when none was found. Never replace an existing
        DMARC record with its starting value. Do not wait for every record to
        read ``"verified"``: optional records (the receiving MX and tracking)
        may stay pending and DMARC ``"recommended"``, so go by the domain's own
        ``status``.
        """
        return self._request(
            "GET", "/v1/domains/" + quote(str(id), safe="") + _query(_body(params, kwargs))
        )

    def verify(self, id: str, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        """Verify a domain via its DNS records; ``status`` becomes ``"verified"``.

        ``records`` carry ``found_value`` and ``next_step`` as on :meth:`get`.
        Go by the domain's own ``status``, not by every record reading
        ``"verified"``.
        """
        return self._request(
            "POST",
            "/v1/domains/" + quote(str(id), safe="") + "/verify" + _query(_body(params, kwargs)),
        )

    def update(self, id: str, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        """Update a domain. ``tracking_subdomain=None`` removes the tracking
        subdomain; omitting it leaves the subdomain alone.

        The merged payload is sent as given — only the query string drops
        ``None`` values — so the removal reaches the wire as ``null``.
        """
        merged = _body(params, kwargs)
        return self._request(
            "PATCH",
            "/v1/domains/"
            + quote(str(id), safe="")
            + _query({"publication_id": merged.get("publication_id")}),
            merged,
        )

    def delete(self, id: str, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        return self._request(
            "DELETE", "/v1/domains/" + quote(str(id), safe="") + _query(_body(params, kwargs))
        )


class TrackingDomains:
    """Tracking sub-domains (CNAME) under a domain — used to serve open-pixel
    and click-tracking links from your own domain. Access via
    ``mailtea.domains.tracking``.
    """

    def __init__(self, request: RequestFn) -> None:
        self._request = request

    def create(self, domain_id: str, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        """Add a tracking sub-domain. Takes ``publication_id`` and ``subdomain``.
        The response ``records`` lists the CNAME to add."""
        merged = _body(params, kwargs)
        return self._request(
            "POST",
            "/v1/domains/"
            + quote(str(domain_id), safe="")
            + "/tracking-domains"
            + _query({"publication_id": merged.get("publication_id")}),
            {"subdomain": merged.get("subdomain")},
        )

    def list(self, domain_id: str, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/v1/domains/"
            + quote(str(domain_id), safe="")
            + "/tracking-domains"
            + _query(_body(params, kwargs)),
        )

    def verify(
        self,
        domain_id: str,
        tracking_domain_id: str,
        params: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        return self._request(
            "POST",
            "/v1/domains/"
            + quote(str(domain_id), safe="")
            + "/tracking-domains/"
            + quote(str(tracking_domain_id), safe="")
            + "/verify"
            + _query(_body(params, kwargs)),
        )

    def delete(
        self,
        domain_id: str,
        tracking_domain_id: str,
        params: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        return self._request(
            "DELETE",
            "/v1/domains/"
            + quote(str(domain_id), safe="")
            + "/tracking-domains/"
            + quote(str(tracking_domain_id), safe="")
            + _query(_body(params, kwargs)),
        )


class DomainClaims:
    """Domain claims. Access via ``mailtea.domains.claims``.

    Use this when adding a domain is refused with ``domain_held_elsewhere``:
    another publication holds the host. Open a claim, publish the TXT record it
    returns to prove you control the DNS, then :meth:`verify` it. On success the
    other publication's domain is released and a fresh one is created for you.
    """

    def __init__(self, request: RequestFn) -> None:
        self._request = request

    def create(self, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        """Open a claim. Takes ``publication_id``, ``name``, an optional
        ``region`` and an optional ``purpose`` (``"email"``, ``"site"`` or
        ``"both"``, default ``"email"``). The response ``records`` lists the TXT record to publish."""
        return self._request("POST", "/v1/domains/claim", _body(params, kwargs))

    def get(self, id: str, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        """Poll a claim. Requires ``publication_id``."""
        return self._request(
            "GET",
            "/v1/domains/claims/" + quote(str(id), safe="") + _query(_body(params, kwargs)),
        )

    def verify(self, id: str, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        """Check the TXT record and complete the claim if it is there.

        Safe to call repeatedly: a record that has not propagated yet leaves the
        claim pending with the same record, so nothing has to be republished. A
        completed claim answers with the fresh ``domain`` beside the claim.
        """
        return self._request(
            "POST",
            "/v1/domains/claims/"
            + quote(str(id), safe="")
            + "/verify"
            + _query(_body(params, kwargs)),
        )

    def cancel(self, id: str, params: Optional[Dict[str, Any]] = None, **kwargs: Any) -> Dict[str, Any]:
        """Withdraw a pending claim. Requires ``publication_id``."""
        return self._request(
            "DELETE",
            "/v1/domains/claims/" + quote(str(id), safe="") + _query(_body(params, kwargs)),
        )
