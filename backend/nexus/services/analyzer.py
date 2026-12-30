"""Junta YOLO e comparação com referências em um único resultado."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from ..db import slugify
from ..repositories import images, profiles, settings, weapons
from . import image_store
from .detector import Detector
from .matcher import AMBIGUOUS_RATIO, OVERLAP, FeatureCache, compare, overlap


class Analyzer:
    def __init__(self, folder: Path, detector: Detector) -> None:
        self.folder = folder
        self.detector = detector
        self.cache = FeatureCache()

    def analyze(self, conn: sqlite3.Connection, image_id: int) -> dict:
        image = images.get(conn, image_id)
        pixels = image_store.load(self.folder, image["file"])
        options = settings.get_all(conn)
        yolo = self._yolo(conn, pixels, options["yolo_confidence"])
        comparison = self._compare(conn, image, pixels, options["min_inliers"])
        return {
            "image": image,
            "yolo": yolo,
            "comparison": comparison,
            "identified": self._merge(conn, yolo, comparison),
        }

    def _yolo(self, conn: sqlite3.Connection, pixels, confidence: float) -> dict:
        status = self.detector.status
        detections = self.detector.predict(pixels, confidence)
        library = weapons.by_slug(conn)
        for item in detections:
            weapon = library.get(slugify(item["class_name"]))
            item["weapon_id"] = weapon["id"] if weapon else None
        return {
            "state": status["state"],
            "message": status["message"],
            "min_confidence": confidence,
            "detections": detections,
        }

    def _compare(self, conn: sqlite3.Connection, image: dict, pixels, min_inliers: int) -> dict:
        # A imagem nunca é comparada com ela mesma: daria 100% sem significar nada.
        references = [r for r in images.list_all(conn, reference=True) if r["id"] != image["id"]]
        result = {"state": "no_references", "min_inliers": min_inliers, "candidates": [], "matches": [],
                  "unreadable": 0}
        if not references:
            return result
        query = self.cache.get(image["file"], lambda: pixels)
        candidates = []
        for ref in references:
            try:
                features = self.cache.get(
                    ref["file"], lambda ref=ref: image_store.load(self.folder, ref["file"])
                )
            except image_store.InvalidImage:
                result["unreadable"] += 1
                continue
            match = compare(query, features)
            candidates.append(
                {
                    "reference_id": ref["id"],
                    "weapon_id": ref["weapon_id"],
                    "weapon_name": ref["weapon_name"],
                    "inliers": match.inliers,
                    "reference_points": match.reference_points,
                    "similarity": match.similarity,
                    "box": match.box,
                    "passed": match.inliers >= min_inliers,
                }
            )
        candidates.sort(key=lambda c: -c["inliers"])
        result["candidates"] = candidates[:10]
        result["matches"] = self._distinct(candidates)
        result["state"] = "match" if result["matches"] else "no_match"
        return result

    @staticmethod
    def _distinct(candidates: list[dict]) -> list[dict]:
        """Uma entrada por arma e uma arma por região da imagem.

        Se duas armas disputam a mesma região com números parecidos, a melhor
        fica marcada como ambígua em vez de ser dada como certa.
        """
        accepted: list[dict] = []
        for item in candidates:
            if not item["passed"]:
                break
            if any(a["weapon_id"] == item["weapon_id"] for a in accepted):
                continue
            rival = next((a for a in accepted if overlap(a["box"], item["box"]) > OVERLAP), None)
            if rival is None:
                accepted.append({**item, "ambiguous_with": None})
            elif rival["ambiguous_with"] is None and (
                item["inliers"] >= AMBIGUOUS_RATIO * rival["inliers"]
            ):
                rival["ambiguous_with"] = item["weapon_name"]
        return accepted

    @staticmethod
    def _merge(conn: sqlite3.Connection, yolo: dict, comparison: dict) -> list[dict]:
        found: dict[int, dict] = {}

        def entry(weapon_id: int) -> dict:
            return found.setdefault(
                weapon_id,
                {"weapon_id": weapon_id, "yolo_confidence": None, "similarity": None,
                 "inliers": None, "ambiguous_with": None},
            )

        for item in yolo["detections"]:
            if item["weapon_id"] is not None:
                target = entry(item["weapon_id"])
                target["yolo_confidence"] = max(
                    target["yolo_confidence"] or 0, item["confidence"]
                )
        for item in comparison.get("matches", []):
            entry(item["weapon_id"]).update(
                similarity=item["similarity"],
                inliers=item["inliers"],
                ambiguous_with=item["ambiguous_with"],
            )
        for weapon_id, item in found.items():
            item["weapon"] = weapons.get(conn, weapon_id)
            item["profiles"] = profiles.list_all(conn, weapon_id=weapon_id)
        return list(found.values())
