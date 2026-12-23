"""The credits (knowledge/credits.py): whose the books are, as each of them says itself, and nothing of what stands in them."""
import pytest

from app.db import SessionLocal
from app.knowledge.credits import own_line
from app.models import KnowledgeChunk, KnowledgeSource

from .conftest import make_user


@pytest.mark.parametrize("printed, line", [
    ("FLYING STARTS. Copyright © 1987, 2012 by Ada N. Berg. All rights reserved under International", "© 1987, 2012 Ada N. Berg"),
    ("Copyright © 2016 by Ada Berg Cover and internal design © 2016 by Lakeside, Inc. Cover design by", "© 2016 Ada Berg"),
    ("by Ada Berg Copyright Ó 2008, 2017 by Ada Berg All Rights Reserved", "© 2008, 2017 Ada Berg"),  # the sign, kept as another letter
    ("NEW YORK FLYING STARTS ® HOW TO Copyright © 2004 LakesideExpress All rights reserved", "© 2004 LakesideExpress"),
    ("www.lakeside.example Copyright © 2009 by Lakeside College, LLC All rights reserved. no part", "© 2009 Lakeside College, LLC"),
    ("SECOND EDITION. Copyright © 2014 by The Westbrook Herald. All rights reserved.", "© 2014 The Westbrook Herald"),
    ("Copyright (c) 2010–2013 Lakeside Press, Inc. Printed in the United States", "© 2010–2013 Lakeside Press, Inc."),
    ("© 2021 the Trustees of Westbrook College", "© 2021 the Trustees of Westbrook College"),
    ("Copyright 2019 Élodie Martin\nLakeside Press", "© 2019 Élodie Martin"),
    ("COPYRIGHT 2017 BY ADA BERG 12 ADA@LAKESIDE.EXAMPLE", "© 2017 ADA BERG"),
    ("You may not make this e-book publicly available. Copyright infringement is against the law. If you", ""),
    ("Contents Copyright Notice Acknowledgments 12 In 2009 the first essays", ""),
    ("EPub Edition © SEPTEMBER 2012 ISBN: 9780000000000", ""),
])
def test_the_line_a_book_prints_about_itself(printed, line):
    assert own_line(printed) == line


def test_everyone_sees_whose_the_books_are(client):
    works = (("Zeppelin starts", "Ada Berg", "shared", "", ["Contents Copyright Notice", "Begin in the middle of a zeppelin.", "Picture © 2001 by Tomas Lund", "It lands.", "Copyright © 2012 by Ada Berg. All rights reserved."]),
             ("Zeppelin landings", "Ida Holm", "shared", "© 2020 Lakeside Press", ["Copyright © 1999 by Ida Holm. All rights reserved."]),  # typed in by the owner
             ("Zeppelin worksheet", "", "shared", "", ["Write down three zeppelins."]),
             ("Zeppelin notes of the owner", "", "admin_only", "", ["Copyright © 2024 by The Owner"]))
    with SessionLocal() as db:
        ids = []
        for title, author, visibility, publication, texts in works:
            s = KnowledgeSource(title=title, author=author, visibility=visibility, publication=publication, rights="reference_only", status="ready")
            db.add(s)
            db.flush()
            db.add_all(KnowledgeChunk(source_id=s.id, idx=n, text=t) for n, t in enumerate(texts))
            ids.append(s.id)
        db.commit()
    owner, student = make_user(client, admin=True), make_user(client)
    try:
        for who in (student, owner):
            got = [w for w in client.get("/api/knowledge/credits", headers=who).json() if w["id"] in ids]
            assert got == [{"id": ids[1], "title": "Zeppelin landings", "author": "Ida Holm", "line": "© 2020 Lakeside Press"},
                           {"id": ids[0], "title": "Zeppelin starts", "author": "Ada Berg", "line": "© 2012 Ada Berg"},
                           {"id": ids[2], "title": "Zeppelin worksheet", "author": "", "line": ""}]
        assert client.get("/api/knowledge/credits").status_code == 401
    finally:
        with SessionLocal() as db:
            for i in ids:
                db.delete(db.get(KnowledgeSource, i))
            db.commit()
