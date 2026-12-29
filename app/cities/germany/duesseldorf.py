"""Reviewed public garages in Düsseldorf. See docs/duesseldorf.md."""

from __future__ import annotations

from typing import TYPE_CHECKING

from mobidrom import MOBIDROM, ParkingFeed

from app.cities.germany.nrw import ReviewedGarages, catalog_record, observation
from app.records import Collection

if TYPE_CHECKING:
    from mobidrom import ParkingPublication, ParkingSite

GARAGES = ReviewedGarages(
    feed=ParkingFeed.PARKING_DUESSELDORF,
    bounds=(6.715, 51.205, 6.805, 51.245),
    expected={
        "103[Heerdt]": "Heerdt",
        "1[PH 01 - Ratinger Tor]": "PH 01 - Ratinger Tor",
        "3[PH 03 - Kunsthalle]": "PH 03 - Kunsthalle",
        "4[PH 04 - Carlsplatz]": "PH 04 - Carlsplatz",
        "5[PH 05 - Carsch-Haus]": "PH 05 - Carsch-Haus",
        "6[PH 06 - Kaufhof Kö]": "PH 06 - Kaufhof Kö",
        "9[PH 09 - KII / Schauspielhaus]": "PH 09 - KII / Schauspielhaus",
        "10[PH 10 - Bleichstraße]": "PH 10 - Bleichstraße",
        "11[PH 11 - Stadtmitte]": "PH 11 - Stadtmitte",
        "12[PH 12 - Kaufhof Wehrhahn]": "PH 12 - Kaufhof Wehrhahn",
        "13[PH 13 - Am Wehrhahn 72]": "PH 13 - Am Wehrhahn 72",
        "16[PH 16 - Japan-Center]": "PH 16 - Japan-Center",
        "108[PH 17 - Grupellostraße]": "PH 17 - Grupellostraße",
        "18[PH 18 - Bendemannstraße]": "PH 18 - Bendemannstraße",
        "20[PH 20 - Charlottenstr. 50]": "PH 20 - Charlottenstr. 50",
        "21[PH 21 - ParkCenter Kö]": "PH 21 - ParkCenter Kö",
        "22[PH 22 - Kreuzstraße 27]": "PH 22 - Kreuzstraße 27",
        "23[PH 23 - Crown]": "PH 23 - Crown",
        "25[PH 25 - Talstraße]": "PH 25 - Talstraße",
        "29[PH 29 - Friedrichstr.]": "PH 29 - Friedrichstr.",
        "34[PH 34 - Kaiser-Park]": "PH 34 - Kaiser-Park",
        "39[PH 39 - Kö-Galerie]": "PH 39 - Kö-Galerie",
        "40[PH 40 - Kreuzstraße 62]": "PH 40 - Kreuzstraße 62",
        "42[PH 42 - Rheinufer]": "PH 42 - Rheinufer",
        "46[PH 46 - SCHADOW ARKADEN]": "PH 46 - SCHADOW ARKADEN",
        "48[PH 48 - SEVENS/Saturn]": "PH 48 - SEVENS/Saturn",
        "50[PH 50 - KÖ 59]": "PH 50 - KÖ 59",
        "51[PH 51 - GAP 15]": "PH 51 - GAP 15",
        "52[PH 52 - Düsseldorf Arcaden]": "PH 52 - Düsseldorf Arcaden",
        "53[PH 53 - Kö-Bogen/Breuninger]": "PH 53 - Kö-Bogen/Breuninger",
        "72[PH 54 - Barbarossaplatz]": "PH 54 - Barbarossaplatz",
    },
    excluded=frozenset(
        [
            "107[FLOAT]",
            "59[P+R Dominikus-Krankenhaus/ Simon-Gatzweiler-Platz]",
            "105[P+R Hamm S]",
            "2[PH 02 - Kunstsammlung]",
            "7[PH 07 - Trinkaus-Center]",
            "8[PH 08 - Hohe Straße]",
            "24[PH 24 - Moll]",
            "26[PH 26 - Luisenstraße]",
            "33[PH 33 - EDEKA/ALDI]",
            "35[PH 35 - Wehrhahn-Center]",
            "37[PH 37 - Hauptbahnhof-Ost]",
            "43[PH 43 - Liesegangstraße]",
            "44[PH 44 - Stern-Verlag]",
            "45[PH 45 - Klosterstraße]",
            "47[PH 47 - Rheinterrasse]",
            "1[PQu 01 - Altstadt]",
            "2[PQu 02 - Kö]",
            "3[PQu 03 - Schadowstraße]",
            "4[PQu 04 - Hauptbahnhof]",
            "5[PQu 05 - Friedrichstadt]",
            "6[PQu 06 - Nordstraße]",
        ]
    ),
)


class Municipality:
    """Validate the entire reviewed list before building either delivery."""

    def __init__(self, snapshot: ParkingPublication | None = None) -> None:
        """Optionally replay a saved response for local review."""
        self.snapshot = snapshot

    async def _sites(self) -> tuple[ParkingSite, ...]:
        if self.snapshot is not None:
            return GARAGES.select(self.snapshot)
        async with MOBIDROM() as client:
            return await GARAGES.fetch(client)

    async def collect(self) -> Collection:
        """Only the independently reviewed set has a known total."""
        sites = await self._sites()
        return Collection(
            [catalog_record(site) for site in sites],
            len(GARAGES.expected),
            1,
            complete=True,
        )

    async def observe(self) -> Collection:
        """Preserve each source clock, even when it regresses or is absent."""
        sites = await self._sites()
        return Collection(
            [observation(site) for site in sites],
            len(GARAGES.expected),
            1,
            complete=True,
            identity_records=[catalog_record(site) for site in sites],
        )
