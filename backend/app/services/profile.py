"""Personalized writing profile, built only with explicit consent and only from the user's own reviews."""
from collections import Counter

from sqlalchemy import select

from ..models import Review, User, WritingProfile
from .flags import flag_enabled


def update_profile(db, user_id: int):
    user = db.get(User, user_id)
    if not user or not user.profile_consent or not flag_enabled(db, "writing_profile"):
        return None
    reviews = list(db.scalars(select(Review).where(Review.user_id == user_id, Review.status == "completed").order_by(Review.id.desc()).limit(40)))
    sent_lens, cliches, rep, mech, weak_dims, mode_counts = [], Counter(), Counter(), Counter(), Counter(), Counter()
    for r in reviews:
        m = r.metrics or {}
        mode_counts[r.mode] += 1
        if m.get("avg_sentence_length"):
            sent_lens.append(m["avg_sentence_length"])
        for c in m.get("cliches", []):
            cliches[c["phrase"].lower()] += 1
        for w in m.get("repeated_words", []):
            rep[w["word"]] += 1
        for x in m.get("mechanics", []):
            mech[x["issue"]] += 1
        for s in (r.result or {}).get("scores", []):
            if s["score"] <= 2:
                weak_dims[s["dimension"]] += 1
    data = {
        "reviews_analysed": len(reviews),
        "avg_sentence_length": round(sum(sent_lens) / len(sent_lens), 1) if sent_lens else None,
        "recurring_phrases": [{"phrase": p, "essays": n} for p, n in cliches.most_common(8)],
        "frequently_repeated_words": [{"word": w, "reviews": n} for w, n in rep.most_common(8) if n >= 2],
        "recurring_mechanics": [{"issue": i, "count": n} for i, n in mech.most_common(6)],
        "dimensions_often_flagged": [{"dimension": d, "times": n} for d, n in weak_dims.most_common(5)],
        "review_modes_used": dict(mode_counts),
        "preferences": user.preferences or {},
        "note": "Patterns are observations, not errors. A repeated habit can be part of your voice.",
    }
    prof = db.scalar(select(WritingProfile).where(WritingProfile.user_id == user_id))
    if not prof:
        prof = WritingProfile(user_id=user_id, data=data)
        db.add(prof)
    else:
        prof.data = data
    db.commit()
    return data
