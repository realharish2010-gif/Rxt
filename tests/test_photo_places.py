"""The nightly places made from photos (photo_places.py, photo_measure.py; Harish, 2026-12-25). No network, no Blender."""
import hashlib
import json
import os
import pathlib
import random
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import photo_places as pp
import ready_places
import reserve

try:
    import cv2
    import numba  # noqa: F401  (photoview.py)
    import numpy as np
    import OpenEXR
    import photo_measure as pm
except ImportError:
    cv2 = None


def photo(name="Old Street", category="Streets & Town/Streets", tags=(), size=16384, likes=5, **more):
    return {"name": name, "category": category, "tags": list(tags), "description": "", "max_resolution": [size, size // 2], "download_count": likes, **more}


class Choosing(unittest.TestCase):
    def test_only_fitting_photos(self):
        fits = lambda p, name="old_street": pp.fits(name, p)
        self.assertTrue(fits(photo()))
        self.assertTrue(fits(photo("Piazza San Marco Warm")))                       # "war" only as a word of its own
        for bad in (photo("St Anne Chapel"), photo(tags=["cemetery"]), photo("Old Pub"), photo(category="Studio & Lighting/Softbox"), photo(size=8192),
                    photo(category="Interiors/Religious Buildings"), photo("War Museum"), photo("Photo Studio 3"), photo("Hospital Room"), photo(category="Pure Skies")):
            self.assertFalse(fits(bad), bad)
        self.assertFalse(fits(photo(category="Interiors/Retail & Commercial/Offices"), "blender_institute"))        # full of people

    def test_every_photo_has_the_type_a_viewer_would_give_it(self):
        for name, category, want in (
                ("some_mall", "Interiors/Retail & Commercial/Malls & Markets", "mall"), ("a_shop", "Interiors/Retail & Commercial/Shops & Stores", "shop"),
                ("a_room", "Interiors/Dining & Hospitality/Restaurants", "restaurant"), ("a_bar", "Interiors/Dining & Hospitality/Bars & Pubs", None),
                ("a_hall", "Interiors/Cultural & Civic/Theatres & Cinemas", "cinema"), ("fish", "Interiors/Cultural & Civic/Aquariums", "museum"),
                ("a_hangar", "Industrial/Factories & Warehouses/Aircraft Hangars", "airport"), ("store_hall", "Industrial/Factories & Warehouses/Warehouse Interiors", "workshop"),
                ("a_yard", "Industrial/Yards & Terminals", "ruin"), ("raceway", "Streets & Town/Streets & Alleys/Race Tracks", "track"),
                ("a_road", "Streets & Town/Streets & Alleys/City Streets", "street"), ("the_shore", "Coast & Water/Rivers & Lakes/Lakeshores", "lake"),
                ("the_sea", "Coast & Water/Beaches/Sandy Beaches", "beach"), ("graves", "Parks & Gardens/Parks/Cemeteries", None), ("a_sky", "Pure Skies", None),
                ("rostock_laage_airport", "Interiors/Halls & Venues/Transit Stations", "airport"), ("bank_vault", "Interiors/Workshops & Garages/Industrial Workshops", "finance")):
            self.assertEqual(pp.type_of(name, photo(category=category)), want, name)
        self.assertEqual(sum(1 for _, indoors, _ in pp.TYPES.values() if indoors), 12)

    def test_the_types_take_turns_and_no_photo_is_tried_twice(self):
        photos = {f"{t}_{n}": photo(category=c) for n in range(4) for t, c in (
            ("mall", "Interiors/Retail & Commercial/Malls & Markets"), ("road", "Streets & Town/Streets & Alleys/City Streets"), ("sea", "Coast & Water/Beaches/Sandy Beaches"))}
        tried, have, rng, got = set(), {}, random.Random(1), []
        for day in range(12):
            p = pp.pick(photos, tried, have, rng)
            self.assertNotIn(p, tried)
            tried.add(p)
            have[p] = {"type": pp.type_of(p, photos[p]), "made": f"2027-01-{day + 1:02d}"}
            got.append(p.split("_")[0])
        for n in range(4):
            self.assertEqual(sorted(got[3 * n:3 * n + 3]), ["mall", "road", "sea"])                     # each once a round
        self.assertTrue(all(a != b for a, b in zip(got, got[1:])), got)                                 # never the same twice in a row
        self.assertNotEqual(got[:3] * 4, got)                                                           # and every round is shuffled anew
        self.assertIsNone(pp.pick(photos, tried, have, rng))
        self.assertEqual({pp.pick(photos, set(), {}, rng, {"mall", "beach"}).split("_")[0] for _ in range(9)}, {"road"})
        after = {"x": {"type": "street", "made": "2027-01-01"}, "y": {"type": "mall", "made": "2026-12-31"}, "z": {"type": "beach", "made": "2026-12-30"}}
        self.assertEqual({pp.pick(photos, set(), after, rng).split("_")[0] for _ in range(9)}, {"mall"})    # after a street something indoors

    def test_about_every_fourth_place_is_there_at_night(self):
        photos = {f"road_{n}": photo() for n in range(40)} | {f"road_night_{n}": photo() for n in range(9)}
        photos |= {f"square_{n}": photo(attributes={"time_of_day": "dusk"}) for n in range(9)}
        tried, have, rng = set(), {}, random.Random(2)
        for day in range(24):
            p = pp.pick(photos, tried, have, rng)
            tried.add(p)
            have[p] = {"type": "street", "dark": pp.dark(p, photos[p]), "made": f"2027-01-{day + 1:02d}"}
        self.assertEqual(sum(v["dark"] for v in have.values()), 6)


class Judging(unittest.TestCase):
    def answer(self, **spots):
        base = {"real": 9, "faults": [], "people": False, "brands": False, "sensitive": False, "about": "a row of old houses"}
        return {"title": "Old street", "mood": "soft morning light", "spots": {k: {**base, **v} for k, v in spots.items()}}

    def test_only_spots_without_problems_are_kept(self):
        good, bad = pp.verdict(self.answer(a={}, b={"faults": ["floating"]}, c={"people": True}, d={"brands": True}, e={"real": 6}, f={"faults": ["dull"]},
                                           g={"sensitive": True}, h={"faults": ["Bent"]}))
        self.assertEqual(sorted(good), ["a", "f"])
        self.assertEqual(sorted(bad), ["b", "c", "d", "e", "g", "h"])
        good, bad = pp.verdict(self.answer(a={"sensitive": True}, b={"sensitive": True, "faults": ["torn"]}), asked=True)      # a photo somebody chose
        self.assertEqual((sorted(good), bad), (["a"], {"b": "torn"}))

    def test_an_answer_has_every_spot(self):
        self.assertTrue(pp.answered(self.answer(a={}, b={}), ["a", "b"]))
        self.assertFalse(pp.answered(self.answer(a={}), ["a", "b"]))
        self.assertFalse(pp.answered(self.answer(a={"people": "no"}), ["a"]))
        self.assertFalse(pp.answered({"title": "x"}, ["a"]))

    def test_the_question_names_every_picture_and_its_json_shape_is_valid(self):
        text = pp.prompt({"a": b"", "b": b""}, "a street in Rome")
        self.assertIn("a.jpg is spot a, b.jpg is spot b", text)
        shape = json.loads(text[text.rindex("Return ONLY JSON: ") + 18:])
        self.assertEqual(list(shape["spots"]), ["a", "b"])

    def test_spots_get_short_names(self):
        self.assertEqual(pp._names(["old stone bridge, trees behind", "a wide bridge", "the", "row of colourful houses"]), ["bridge", "bridge2", "spot", "houses"])


class Night(unittest.TestCase):
    """The night's order of things, with the making itself replaced."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        places = pathlib.Path(self.dir.name) / "photorealism" / "places"
        places.mkdir(parents=True)
        self.photos = {f"{name}_{n}": photo(category=c) for n in range(20) for name, c in (
            ("street", "Streets & Town/Streets"), ("sea", "Coast & Water/Beaches"), ("park", "Parks & Gardens/Parks"), ("hill", "Mountains & Hills/Valleys"),
            ("wood", "Forest & Woodland/Forest"), ("lake", "Coast & Water/Rivers & Lakes"), ("sand", "Desert & Arid/Dunes"), ("farm", "Fields & Countryside/Farmland"))}
        self.sent = []
        for target, name, value in ((pp, "PLACES", places), (pp, "NIGHTS", places / "nights.json"), (ready_places, "STYLES", pathlib.Path(self.dir.name)),
                                    (pp, "_get", lambda url: mock.Mock(json=lambda: self.photos)),
                                    (ready_places, "publish", lambda *a: self.sent.append(a))):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def place(self, pid):
        pp.save(pid, {"title": pid, "about": "soft light", "type": pp.type_of(pid, self.photos.get(pid, photo())), "made": pp.tonight(), "source": {"photo": pid},
                      "photo": {"eye": 1.5}, "data": {},
                      "spots": {"houses": {"about": "old houses", "mark": [0, 2], "az": 0, "room": 1.3}}})
        return pid, {}

    def test_a_photo_that_makes_no_place_is_followed_by_the_next(self):
        said = iter([pp.NotUsable("no free ground"), ValueError("odd file"), None])

        def make(photo_, *a):
            e = next(said)
            if e:
                raise e
            return self.place(photo_)
        with mock.patch.object(pp, "make", make), mock.patch.object(pp, "FIRST", 1):
            got = pp.night()
            log = pp.nights()
            self.assertEqual([n.get("why") for n in log], ["no free ground", "error: ValueError: odd file", None])
            self.assertEqual((log[-1]["place"], len(self.sent)), (got, 1))
            self.assertIn(f"`{got}/houses` old houses", (pp.PLACES / "MENU.md").read_text())
            self.assertIn("already", pp.needed())
            with mock.patch.object(pp, "make", lambda *a: self.fail("one place a night")):
                self.assertIsNone(pp.night())

    def test_more_places_a_night_until_every_type_has_one(self):
        made = []
        with mock.patch.object(pp, "make", lambda p, *a: self.place(p)):
            for day in range(1, 6):
                with mock.patch.object(pp, "tonight", lambda: f"2027-01-{day:02d}"):
                    pp.night()
                    made.append(len(pp.made()) - sum(made))
                    self.assertIn("already", pp.needed())
        self.assertEqual(made, [3, 3, 2, 1, 1])                           # eight types
        self.assertEqual(len({p["type"] for p in pp.made().values()}), 8)

    def test_a_night_without_a_good_photo_ends(self):
        def make(*a):
            raise pp.NotUsable("no free ground")
        with mock.patch.object(pp, "make", make):
            self.assertIsNone(pp.night())
            self.assertIsNone(pp.night())                                 # the backup run tries as many again
            self.assertEqual(len(pp.nights()), 2 * pp.TRIES)
            self.assertIn("none made a good place", pp.needed())
            types = [n["type"] for n in pp.nights()]
            self.assertLessEqual(max(map(types.count, types)), pp.EACH)   # after some bad photos of one type it is another one's turn
        self.assertEqual(len({n["photo"] for n in pp.nights()}), 2 * pp.TRIES)

    def test_when_everything_breaks_the_run_fails(self):
        with mock.patch.object(pp, "make", mock.Mock(side_effect=OSError("no internet"))), self.assertRaises(OSError):
            pp.night()

    def test_a_place_without_its_data_is_not_listed(self):
        with mock.patch.object(pp, "make", lambda p, *a: self.place(p)), mock.patch.object(ready_places, "publish", mock.Mock(side_effect=RuntimeError("push"))), \
                self.assertRaises(RuntimeError):
            pp.night()
        self.assertEqual(pp.made(), {})

    def test_it_stops_at_the_limit(self):
        with mock.patch.object(pp, "MOST", 1):
            self.assertEqual(pp.needed(), "")
            self.place("one_street")
            self.assertIn("limit", pp.needed())

    def test_a_certain_photo_can_be_asked_for(self):
        with mock.patch.object(pp, "make", lambda p, *a: self.place(p)):
            self.assertEqual(pp.night("street_7"), "street_7")
            self.assertEqual(pp.night("street_8, sea_1,street_9"), "street_9")       # or several, one after the other
            self.assertEqual(set(pp.made()), {"street_7", "street_8", "street_9", "sea_1"})
        for wrong in ("no_such_photo", "street_7"):                       # the other one is a place already
            with self.assertRaises(SystemExit):
                pp.night(wrong)


@unittest.skipUnless(cv2, "needs opencv, numba and OpenEXR (reel_styles/photorealism/scripts/requirements.txt)")
class Measuring(unittest.TestCase):
    """A room of known size: what the networks would measure in it must become that room again."""

    EYE, HALF, UP = 1.5, (3.0, 5.0), 2.4                                  # the lens 1.5 m high; walls 3 and 5 m away; ceiling 2.4 m above the lens

    @classmethod
    def setUpClass(cls):
        w, h = 4096, 2048
        a = ((np.arange(w) + .5) / w * 2 * np.pi - np.pi)[None]
        e = pm.elevation(h)[:, None]
        d = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e) * np.ones_like(a)], -1)
        near = np.maximum.reduce([np.abs(d[..., 0]) / cls.HALF[0], np.abs(d[..., 1]) / cls.HALF[1], d[..., 2] / cls.UP, -d[..., 2] / cls.EYE])
        cls.true, rng = near.astype(np.float32), np.random.default_rng(3)
        wobble = cv2.GaussianBlur(rng.normal(size=(h, w)).astype(np.float32), (0, 0), 30)
        cls.shape = pm.world((near * np.exp(.04 * wobble / wobble.std())).astype(np.float32), cls.EYE, say=lambda *a: None)

    def test_the_room_comes_out_as_it_is(self):
        off = np.abs(np.log(self.shape["inv"] / self.true))
        self.assertLess(np.median(off), .02)
        self.assertLess(np.percentile(off, 95), .08)

    def test_walls_are_straight(self):
        w, a = self.shape["wall"], (np.arange(4096) + .5) / 4096 * 2 * np.pi - np.pi
        x, y = np.sin(a) / w, np.cos(a) / w
        side = np.abs(np.degrees(a) - 90) < 25                            # the wall 3 m to the right
        self.assertLess(np.ptp(x[side]), .12)
        self.assertAlmostEqual(float(np.median(x[side])), 3.0, delta=.15)
        self.assertAlmostEqual(float(np.median(y[np.abs(np.degrees(a)) < 20])), 5.0, delta=.25)

    def seen(self, wrong):
        """What becomes of the room if the networks see it wrong by that much, away from its floor."""
        return pm.world((self.true * wrong).astype(np.float32), self.EYE, say=lambda *a: None)

    def test_the_corner_of_a_room_is_no_deep_hole(self):
        az, el = np.meshgrid((np.arange(4096) + .5) / 4096 * 360 - 180, np.degrees(pm.elevation(2048)))
        got = self.seen(np.where((np.abs(az - 31) < 2.5) & (el > 17) & (el < 30), .25, 1))      # dark, where two walls and the ceiling meet
        there = (np.abs(az - 31) < 14) & (np.abs(el) < 12)
        self.assertLess(np.abs(np.log(got["inv"] / self.true))[there].max(), .1)
        self.assertEqual(float(got["rim"][there].max()), 0)              # nothing stands in front of the walls

    def test_a_ceiling_is_flat_and_has_no_hole_above_the_lens(self):
        el = np.degrees(pm.elevation(2048))[:, None]
        got = self.seen(np.where(self.true < np.sin(np.radians(el)) / self.UP * 1.001, 1 + .35 * np.clip((62 - el) / 35, 0, 1), 1) * (el < 78))
        there = np.repeat((el > 46) & (el < 88), 4096, 1)
        self.assertLess(np.percentile(np.abs(np.log(got["inv"] / self.true))[there], 98), .1)

    def test_there_is_room_for_a_character_and_the_camera(self):
        s = np.full((2048, 4096, 3), .2, np.float32) * (1 + .3 * np.random.default_rng(1).random((2048, 4096, 1), np.float32))
        found = pm.views(self.shape, s, {"eye": self.EYE})
        self.assertGreaterEqual(len(found), 2)
        for v in found:
            (x0, y0, _), (x1, y1, _) = v["cam"]
            self.assertTrue(x0 < 0 < x1 and y0 < 0 < y1 < v["away"])

    def test_in_a_full_room_the_camera_stays_near_the_tripod(self):
        e, a = pm.elevation(2048)[:, None], ((np.arange(4096) + .5) / 4096 * 2 * np.pi - np.pi)[None]
        far = self.EYE / np.maximum(np.tan(-e), 1e-3)
        aisle = (np.abs(far * np.sin(a)) < .66) & (far * np.cos(a) > -.5) & (far * np.cos(a) < 3) & (e < 0)       # 1.3 m wide between the tables
        s = np.full((2048, 4096, 3), .2, np.float32)
        s[::7, ::5] = .3
        found = pm.views({**self.shape, "level": aisle}, s, {"eye": self.EYE})
        self.assertEqual([v["room"] for v in found], [.4])
        (x0, y0, z0), (x1, y1, z1) = found[0]["cam"]
        self.assertLess(abs(found[0]["az"]), 15)
        self.assertTrue(-.4 < x0 < 0 < x1 < .4 and -.8 < y0 < 0 < y1 < .6 and .6 < z0 < z1 < 1.8, found)

    def test_nobody_stands_where_the_ground_drops(self):
        e, h = np.degrees(pm.elevation(2048))[:, None], 1.5
        deep = self.true.copy()
        a = (np.arange(4096) + .5) / 4096 * 360 - 180
        pit = (e < -20) & (e > -40) & (np.abs(a) < 40)                    # a ditch 1.8 to 4 m ahead, half a metre deep
        deep[pit] = (deep * h / (h + .5))[pit]
        shape = pm.world(deep, h, say=lambda *a: None)
        s = np.full((2048, 4096, 3), .2, np.float32)
        s[::7, ::5] = .3
        there = [v["az"] for v in pm.views(shape, s, {"eye": h})]
        self.assertTrue(there)
        self.assertTrue(all(abs(b) > 40 for b in there), there)

    def test_a_bend_in_the_measured_floor_is_no_step(self):
        e, a = pm.elevation(2048)[:, None], ((np.arange(4096) + .5) / 4096 * 2 * np.pi - np.pi)[None]
        higher = self.EYE / (self.EYE - .22)                              # 22 cm
        bent = (np.abs(np.degrees(e) + 35) < 3.5) & (np.degrees(a) > -40) & (np.degrees(a) < 100)      # equally far away all along
        floor = lambda deep: pm.world(deep.astype(np.float32), self.EYE, say=lambda *a: None)["level"]
        self.assertGreater(floor(np.where(bent, self.true * higher, self.true))[bent].mean(), .95)
        y = np.cos(a) * self.EYE / np.maximum(np.tan(-e), 1e-3)           # a real step, 2 to 2.4 m ahead
        step = (y > 2) & (y < 2.4) & (np.abs(a) < np.radians(50)) & (e < 0)
        self.assertLess(floor(np.where(step, self.true * higher, self.true))[step].mean(), .3)

    def test_a_railing_stays_in_one_piece(self):
        e, a = pm.elevation(2048)[:, None], ((np.arange(4096) + .5) / 4096 * 2 * np.pi - np.pi)[None]
        true = np.maximum(np.maximum(np.abs(np.sin(a)), np.abs(np.cos(a))) * np.cos(e) / 40, -np.sin(e) / self.EYE)      # walls 40 m away
        far = 4 / np.maximum(np.cos(a), 1e-3)                             # the railing stands 4 m ahead: bars every 18 cm, posts every 1.6 m
        x, z = far * np.sin(a), self.EYE + far * np.tan(e)
        bars = (np.abs((z - .15) % .18 - .09) > .06) & (z > .1) | (np.abs((x + .8) % 1.6 - .8) > .74)
        there = bars & (z > 0) & (z < 1.15) & (np.abs(a) < np.radians(60))
        shape = pm.world(np.where(there, np.cos(e) / far, true).astype(np.float32), self.EYE, say=lambda *a: None)
        for x, y, z, turn in ((-.7, -1.5, .8, 8), (.7, .8, 1.3, -8)):
            self.assertLess(pm.shredded(shape, self.EYE, x, y, z, 0, turn), .8 * pm.SHREDS)
        r, c = pm.row(-15, 2048), np.abs(np.degrees(a[0])) < 40
        self.assertLess(np.abs(np.log(np.cos(e[r, 0]) / np.maximum(shape["near"][r], 1e-6) / far[0]))[c].max(), .1)

    def test_a_post_stays_upright_and_slides_over_the_wall(self):
        import photoview
        e, a = pm.elevation(2048)[:, None], ((np.arange(4096) + .5) / 4096 * 2 * np.pi - np.pi)[None]
        post = (np.abs(a - np.radians(-8)) < np.radians(2.2)) & (np.cos(e) / 2.5 > self.true) & (e > -np.arctan(self.EYE / 2.5))       # 2.5 m away, from the ground to the ceiling
        shape = pm.world(np.where(post, np.cos(e) / 2.5, self.true).astype(np.float32), self.EYE, say=lambda *a: None)
        middle, r = int((-8 + 180) / 360 * 4096), pm.row(-10, 2048)
        self.assertAlmostEqual(float(np.cos(e[r, 0]) / shape["near"][r, middle]), 2.5, delta=.15)
        self.assertAlmostEqual(float(np.cos(e[r, 0]) / shape["inv"][r, middle]), 5 / np.cos(np.radians(8)), delta=.3)       # behind it the wall goes on
        im = np.where(post[..., None], np.float16([.9, 0, 0]), np.float16([.2, .2, .2])).astype(np.float16)
        light = np.nan_to_num(np.arange(65536, dtype=np.uint16).view(np.float16).astype(np.float32), posinf=0, neginf=0)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = (1, 0, 0), (0, 0, 1), (0, -1, 0), (.5, -.6, 1.2)
        _, seen = photoview.shot(M, 300., 0., 400, 225, self.EYE, np.ascontiguousarray(im).view(np.uint16), light, shape, 1)
        red = seen[..., 0] - seen[..., 1] > .4
        x = np.array([np.nonzero(row)[0].mean() if row.any() else np.nan for row in red[60:300]])
        self.assertGreater(np.isfinite(x).mean(), .95)
        self.assertLess(np.nanpercentile(np.abs(x - np.nanmedian(x)), 95), 2)                 # straight from top to bottom
        there = np.array([2.5 * np.sin(np.radians(-8)) - .5, 2.5 * np.cos(np.radians(-8)) + .6])
        self.assertAlmostEqual(float(np.nanmedian(x)), 112 + 300 * there[0] / there[1], delta=3)
        self.assertLess(red.mean(), 1.6 * 300 * .19 / there[1] / 225)                         # and no wider: nothing is smeared beside it

    def test_a_table_right_beside_the_camera_is_seen(self):
        import photoview
        e, a = pm.elevation(1024)[:, None], ((np.arange(2048) + .5) / 2048 * 2 * np.pi - np.pi)[None]
        room = np.maximum(self.true[::2, ::2], 0)
        top = (np.abs(a) < np.radians(35)) & (e < np.radians(-20)) & (e > np.radians(-60)) & (np.sin(-e) / .6 > room)       # a flat top .6 m below the lens
        shape = {"inv": room, "near": np.where(top, np.sin(-e) / .6, 0).astype(np.float32), "rim": top.astype(np.float32), "aside": np.zeros((*room.shape, 2), np.float32)}
        im = np.where(top[..., None], np.float16([.9, 0, 0]), np.float16([.2, .2, .2])).astype(np.float16)
        light = np.nan_to_num(np.arange(65536, dtype=np.uint16).view(np.float16).astype(np.float32), posinf=0, neginf=0)
        M, t = np.eye(4), np.radians(45)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = (1, 0, 0), (0, np.sin(t), np.cos(t)), (0, -np.cos(t), np.sin(t)), (0, .1, self.EYE - .1)       # half a metre above it, looking down
        z, seen = photoview.shot(M, 300., 0., 400, 225, self.EYE, np.ascontiguousarray(im).view(np.uint16), light, shape, 1)
        self.assertGreater((seen[150:250, 60:165, 0] > .6).mean(), .98)
        self.assertAlmostEqual(float(z[200, 112]), .5 / np.sin(t), delta=.04)

    def test_a_closer_look_finds_thin_posts(self):
        e, a = pm.elevation(2048)[:, None], ((np.arange(4096) + .5) / 4096 * 2 * np.pi - np.pi)[None]
        plane = np.maximum(-np.sin(e), 0) / self.EYE
        square = np.maximum(plane, np.cos(e) / 40).astype(np.float32) * np.ones_like(a, np.float32)                 # houses 40 m away all around
        post = (np.abs(a - np.radians(20)) < np.radians(.3)) & (np.cos(e) / 8 > plane) & (e < -np.arctan(.5 / 8))      # 8 m away, 1 m high, 8 cm wide

        class Nets:                                                                                                # the "photo" shows how near everything is
            def nearer(self, im):
                return im[..., 0] * np.linalg.norm(pm.rays(0, 0, 30, len(im), len(im)), axis=-1) * 3 + .2
        with mock.patch.object(pm, "tone", lambda x: x):
            found = pm._posts(square, np.repeat(np.where(post, np.cos(e) / 8, square)[..., None], 3, 2).astype(np.float32), Nets())
        self.assertGreater((found > 1.15 * square)[post & (e > np.radians(-8))].mean(), .8)
        self.assertLess((found > 1.05 * square)[cv2.dilate(post.astype(np.uint8), np.ones((9, 9))) == 0].mean(), 1e-5)      # and nothing else
        shape, r = pm.world(found, self.EYE, say=lambda *a: None), pm.row(-5, 2048)
        self.assertAlmostEqual(float(np.cos(e[r, 0]) / shape["near"][r, int((20 + 180) / 360 * 4096)]), 8, delta=.6)

    def test_the_corner_of_a_house_is_a_wall_and_a_tree_is_not(self):
        az = (np.arange(4096) + .5) / 4096 * 360 - 180
        house = np.sin(np.radians(45 - np.minimum(np.abs(az - 10), 25))) / np.sin(np.radians(45)) / 20         # its corner 20 m away, its sides go off at 45 degrees
        true = np.where(np.abs(az - 10) < 25, house, 1 / 60).astype(np.float32)
        seen = np.where(np.abs(az - 18) < 1.5, 1 / 8, np.where(np.abs(az - 100) < 4, 1 / 15, true)).astype(np.float32)         # a post before it, a tree elsewhere
        off = np.abs(np.log(pm._without_posts(seen) / true))[np.abs(np.abs(az - 10) - 25) > .6]
        self.assertLess(off.max(), .03)

    def test_the_floors_of_a_house_go_on_straight_behind_a_post(self):
        az, e = (np.arange(4096) + .5) / 4096 * 2 * np.pi - np.pi, pm.elevation(2048)
        level = np.maximum(.6 * np.sin(az) + .8 * np.cos(az), .01) / 12    # one over the distance of a long wall
        across = np.zeros((2048, 4096), np.float32)
        across[700:1000, 2400:2430] = -60
        rows = pm._level(across, (level[None] * np.cos(e)[:, None]).astype(np.float32))
        high = lambda r, c: np.tan(np.pi / 2 - (r + .5) / 2048 * np.pi) / level[c]
        for r, c in ((720, 2405), (850, 2415), (990, 2425)):
            self.assertAlmostEqual(float(high(r + rows[r, c], c - 60)), float(high(r, c)), delta=.03)
        self.assertFalse(rows[:600].any())

    def test_no_sky_shows_below_the_skyline_behind_a_bush(self):
        h, w = 1024, 2048
        y, x = np.mgrid[:h, :w].astype(np.float32)
        leaves = cv2.GaussianBlur(np.random.default_rng(5).normal(size=(h, w)).astype(np.float32), (0, 0), 3)
        land = pm.row(1, h)                                               # hills a degree high all around, a bush of four degrees before them
        bush = ((x - 950) / 60) ** 2 + ((y - land - 8) / 34) ** 2 + .35 * leaves / leaves.std() < 1
        bush = cv2.morphologyEx(bush.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
        air = (y < land) & ~bush
        far = np.maximum(np.full((h, w), 1 / 250, np.float32), np.maximum(-np.tan(pm.elevation(h)), 0)[:, None] / 1.6).astype(np.float32)
        aside = pm._layer(bush, np.where(bush, 1 / 12, 0).astype(np.float32), np.zeros((h, w), np.float32), far, air)["aside"]
        behind = bush & (y > land + 2)
        self.assertGreater(behind.sum(), 2000)
        r, c = np.clip(y + aside[..., 1], 0, h - 1).astype(int), (x + aside[..., 0]).astype(int) % w
        self.assertFalse((air | bush)[r, c][behind].any())                # there the land goes on, neither sky nor the bush itself

    def test_nothing_is_looked_up_between_two_sides(self):
        import photoview
        pic = np.zeros((64, 128, 2), np.float32)
        pic[:, 64:, 0] = 50                                               # left of the middle nothing is moved, right of it 50 columns
        pic[..., 1] = np.arange(64)[:, None]
        for x in np.linspace(-.04, .04, 9):
            found = photoview._elsewhere(float(x), 1., .01, pic)[0]
            self.assertIn(round(float(found), 3), (0., 50.))
        self.assertAlmostEqual(photoview._elsewhere(1., 1., np.tan(np.radians(11.25)) * 2 ** .5, pic)[1], 27.5, delta=.01)    # and evenly where it changes evenly

    def test_everything_a_camera_can_see_stays_sharp(self):
        import photoview
        rng = np.random.default_rng(6)
        im = cv2.resize(rng.random((128, 256, 3)).astype(np.float32), (4096, 2048), interpolation=cv2.INTER_CUBIC).clip(.02)
        spots = {"a": {"az": 40, "view": [22, 58], "cam": [[-.75, -1.9, .3], [.75, 2.0, 2.1]]}}
        info, seen = {"eye": self.EYE, "near": round(float(.98 / self.shape["inv"].max()), 5)}, {}
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            pp.store(im.copy(), {"k": 1.0, "soft": im, "shape": self.shape, "block": info}, d)
            for when in ("before", "after"):
                v = photoview.View(d, info)
                for n, (x, y, z, turn) in enumerate(((-.75, -1.9, .4, 18), (.75, -1.9, 2.0, -18), (.7, 1.9, .5, 18))):
                    a, look = np.radians(40), np.radians(40 + turn)
                    M = np.eye(4)
                    M[:3, 0], M[:3, 1], M[:3, 2] = (np.cos(look), -np.sin(look), 0), (0, 0, 1), (-np.sin(look), -np.cos(look), 0)
                    M[:3, 3] = (x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a), z)
                    seen[when, n] = v.shot(mock.Mock(M=M, f=22 / 36 * 320, sh=0.), 320, 180, 1)[1]
                if when == "before":
                    size = (d / "photo.exr").stat().st_size
                    pp.trim(d, {"photo": info, "spots": spots})
                    self.assertLess((d / "photo.exr").stat().st_size, .8 * size)
        for n in range(3):
            self.assertLess(float(np.percentile(np.abs(seen["before", n] - seen["after", n]), 99.5)), .03, n)

    def test_a_photo_of_an_odd_size_can_be_trimmed(self):
        ends = np.zeros((16, 32), np.float32)
        ends[:, :8] = ends[:, -8:] = 1                                    # what lies behind: at both ends of the picture
        for h, w in ((512, 1024), (515, 1031)):                           # one library photo is 16500 wide, not 16384
            big = pp._bigger(ends, h, w)
            self.assertEqual(big.shape, (h, w))
            self.assertAlmostEqual(float(np.abs(big[:, 0] - big[:, -1]).max()), 0, places=3)
            self.assertEqual((big[h // 2, w // 8], big[h // 2, w // 2]), (1, 0))

    def test_a_photo_without_any_ground(self):
        e = pm.elevation(2048)[:, None]
        with self.assertRaises(pm.NoGround):                              # a well: walls all round, 1 m away
            pm.world(np.repeat(np.cos(e), 4096, 1).astype(np.float32), 1.5, say=lambda *a: None)

    def test_from_the_tripod_the_view_is_the_photo(self):
        import photoview
        rng = np.random.default_rng(5)
        im = cv2.resize(rng.random((32, 64, 3)).astype(np.float32), (2048, 1024), interpolation=cv2.INTER_CUBIC).clip(0)
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            pp.store(im.copy(), {"k": 1.0, "soft": im, "shape": {**self.shape, "inv": self.true}, "block": {"near": .6}}, d)
            v = photoview.View(d, {"eye": self.EYE, "near": .6})
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[2, 3] = (1, 0, 0), (0, 0, 1), (0, -1, 0), self.EYE
        cam = mock.Mock(M=M, f=300., sh=0.)
        z, seen = v.shot(cam, 320, 180, 1)
        self.assertAlmostEqual(float(z[160, 90]), 5.0, delta=.05)
        want = pm.look(im, 0, 0, 2 * np.degrees(np.arctan(90 / 300)), 180, 320)
        self.assertLess(float(np.abs(seen - want).mean()), .01)


class Saving(unittest.TestCase):
    """commit() with real git and a main that moved on during the run."""
    USED = "analytics/intel/claude_usage.json"
    LIMIT = "analytics/intel/claude_limit.json"

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        d = pathlib.Path(self.dir.name)
        self.bot, self.other = d / "bot", d / "other"
        self.git(d, "init", "-q", "--bare", "-b", "main", "up.git")
        self.git(d, "clone", "-q", "up.git", "other")
        self.at(self.other)
        self.place("old_mill")
        pp.write_nights([{"night": "2026-12-28", "photo": "old_mill", "type": "ruin", "place": "old_mill"}])
        pp.menu()
        self.write(self.other / self.USED, {"runs": [{"at": "1"}]})
        self.push()
        self.git(d, "clone", "-q", "up.git", "bot")

    def git(self, folder, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=folder, check=True, capture_output=True, text=True).stdout

    def at(self, folder):
        """The bot's code works in this clone from now on."""
        mock.patch.stopall()
        places = folder / "reel_styles" / "photorealism" / "places"
        for target, name, value in ((pp, "ROOT", folder), (pp, "PLACES", places), (pp, "NIGHTS", places / "nights.json"), (ready_places, "STYLES", folder / "reel_styles"),
                                    (reserve, "ROOT", folder), (pp.time, "sleep", lambda s: None)):
            mock.patch.object(target, name, value).start()
        mock.patch.dict(os.environ, {"GITHUB_REF_NAME": "main", **{f"GIT_{w}_{k}": "t" for w in ("AUTHOR", "COMMITTER") for k in ("NAME", "EMAIL")}}).start()
        self.addCleanup(mock.patch.stopall)

    def write(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False))

    def place(self, pid, title="A place"):
        pp.PLACES.mkdir(parents=True, exist_ok=True)
        pp.save(pid, {"title": title, "about": "soft light", "type": "ruin", "made": "2026-12-29", "source": {"photo": pid}, "photo": {"eye": 1.5}, "data": {},
                      "spots": {"wall": {"about": "old wall", "mark": [0, 2], "az": 0, "room": 1.3}}})

    def push(self):
        self.git(self.other, "add", "-A")
        self.git(self.other, "commit", "-qm", "something else")
        self.git(self.other, "push", "-q", "origin", "HEAD:main")

    def run_of(self, *photos):
        """What a night's run leaves in the bot's clone: the last photo makes no place."""
        self.at(self.bot)
        log = pp.nights()
        for p in photos[:-1]:
            self.place(p)
            (pp.PLACES / p / "wall.webp").write_bytes(p.encode())
            log.append({"night": "2026-12-29", "photo": p, "type": "ruin", "place": p})
        pp.write_nights(log + [{"night": "2026-12-29", "photo": photos[-1], "type": "ruin", "why": "torn"}])
        self.write(self.bot / self.USED, {"runs": [{"at": "1"}, {"at": "3", "for": "a new place"}]})
        self.write(self.bot / self.LIMIT, {"until": "18:20", "noted_at": "3"})

    def test_nothing_is_lost_when_main_got_the_same_new_file(self):
        self.write(self.other / self.LIMIT, {"until": "18:20", "noted_at": "2"})                     # as on 2026-12-29, when git refused to merge
        self.write(self.other / self.USED, {"runs": [{"at": "1"}, {"at": "2", "for": "a spare Reel"}]})
        self.push()
        self.run_of("bus_depot", "rooftop", "dark_wood")
        pp.commit()
        self.git(self.other, "pull", "-q", "origin", "main")
        self.at(self.other)
        self.assertEqual(set(pp.made()), {"old_mill", "bus_depot", "rooftop"})
        self.assertEqual([n["photo"] for n in pp.nights()], ["old_mill", "bus_depot", "rooftop", "dark_wood"])
        self.assertIn("`rooftop/wall`", (pp.PLACES / "MENU.md").read_text())
        site = json.loads((pp.PLACES / "gallery.json").read_text())["places"]                        # the website shows them the next morning
        self.assertEqual([p["id"] for p in site], ["bus_depot", "rooftop"])                          # a place without a picture is left out
        self.assertEqual((pp.PLACES / site[1]["spots"][0]["picture"].split("?")[0]).read_bytes(), b"rooftop")
        self.assertEqual([r["at"] for r in json.loads((self.other / self.USED).read_text())["runs"]], ["1", "2", "3"])
        self.assertEqual(json.loads((self.other / self.LIMIT).read_text())["noted_at"], "3")
        self.assertEqual(self.git(self.bot, "status", "--short"), "")

    def test_a_place_that_was_made_by_hand_meanwhile_stays(self):
        self.run_of("bus_depot", "rooftop", "dark_wood")
        self.at(self.other)
        self.place("rooftop", "Made by hand")
        pp.write_nights(pp.nights() + [{"night": "2026-12-29", "photo": "rooftop", "type": "rooftop", "place": "rooftop"}])
        pp.menu()
        self.push()
        self.at(self.bot)
        pp.commit()
        self.assertEqual({k: v["title"] for k, v in pp.made().items()}, {"old_mill": "A place", "bus_depot": "A place", "rooftop": "Made by hand"})
        self.assertEqual([(n["photo"], n["type"]) for n in pp.nights()], [("old_mill", "ruin"), ("rooftop", "rooftop"), ("bus_depot", "ruin"), ("dark_wood", "ruin")])
        self.assertEqual(self.git(self.bot, "rev-parse", "HEAD"), self.git(self.bot, "ls-remote", "origin", "main").split()[0] + "\n")

    def test_a_run_that_made_nothing_saves_nothing(self):
        self.at(self.bot)
        pp.commit()
        self.assertEqual(self.git(self.bot, "rev-list", "--count", "HEAD").strip(), "1")


class Website(unittest.TestCase):
    """places/gallery.json and the pictures next to it: what the dashboard's Places page shows."""

    def test_every_spot_of_every_place_is_on_the_page(self):
        site = {p["id"]: p for p in json.loads((pp.PLACES / "gallery.json").read_text())["places"]}
        places = ready_places.catalog(pp.STYLE)
        self.assertEqual(set(site), set(places))
        for pid, p in places.items():
            for s, v in zip(site[pid]["spots"], p["spots"], strict=True):
                file, mark = s["picture"].split("?")
                with self.subTest(place=pid, spot=v):                     # after a repair by hand: python photo_places.py pictures <place>
                    self.assertEqual((s["id"], file), (v, f"{pid}/{v}.webp"))
                    self.assertEqual(mark, hashlib.sha256((pp.PLACES / file).read_bytes()).hexdigest()[:8])

    def test_a_new_place_gets_a_picture_of_every_spot(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest("needs opencv")
        with tempfile.TemporaryDirectory() as d, mock.patch.object(pp, "PLACES", pathlib.Path(d)):
            (pp.PLACES / "mill").mkdir()
            for name, light in (("a", 40), ("c", 200)):
                cv2.imwrite(f"{d}/{name}.png", np.full((1920, 1080, 3), light, np.uint8))
            pp._prints("mill", {"wall": "c", "door": "a"}, d)             # the spots got their names after they were filmed
            for name, light in (("wall", 200), ("door", 40)):
                im = cv2.imread(f"{d}/mill/{name}.webp")
                self.assertEqual(im.shape, (1920, 1080, 3))
                self.assertAlmostEqual(im.mean(), light, delta=3)


@unittest.skipUnless(cv2, "needs opencv")
class Light(unittest.TestCase):
    def shot(self, coin, around=90):
        im = np.full((960, 1620, 3), around, np.uint8)
        cv2.circle(im, (810, 620), 200, tuple(int(255 * c) for c in coin[::-1]), -1)
        return cv2.imencode(".jpg", im)[1].tobytes()

    def test_the_coin_is_brought_to_the_approved_gold(self):
        place = {"look": {"ev": 0.0}, "photo": {}, "spots": {"a": {}, "b": {}}}
        self.assertTrue(pp.balance(place, {"a": self.shot((.4, .3, .05)), "b": self.shot(pp.GOLD)}))
        self.assertGreater(min(place["spots"]["a"]["gold"]), 1.5)         # too dark: more light
        for v in place["spots"]["b"]["gold"][:2]:
            self.assertAlmostEqual(v, 1 / 2 ** (place["look"]["ev"]), delta=.15)          # right already: only the exposure is taken back

    def test_a_shot_without_the_coin_says_nothing(self):
        self.assertIsNone(pp.gold(self.shot((.3, .3, .3))))


class TheWorkflow(unittest.TestCase):
    def test_it_follows_the_health_check_and_saves_after_a_failure(self):
        text = (ROOT / ".github" / "workflows" / "places.yml").read_text()
        for part in ('workflows: ["Daily health check"]', "photo_places.py need", 'photo_places.py night "$PHOTO"', "!cancelled()", "photo_places.py commit", "alerts.py failed", "MUSIC_KEY"):
            self.assertIn(part, text)
        self.assertNotIn("${{ inputs.photo }}\"", text)                  # only ever handed over as a variable, never pasted into a command


if __name__ == "__main__":
    unittest.main()
