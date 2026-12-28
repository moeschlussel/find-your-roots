"""Role, session, attachment and workflow checks using fictional data only."""
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from werkzeug.security import generate_password_hash
from server import SITE, app_for, database, initialize, safe_attachment, update_case

ORIGIN = "http://127.0.0.1:8080"
PASSWORD = "fictional-archive-test-password"


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        initialize(self.folder)
        case = json.loads((SITE / "sample/vale.json").read_text())
        asset = case["sources"][0]
        asset.update(asset="approved-demo",assetType="image")
        case["tour"]=[dict(title="Fictional tour",text="Test fixture",media="fictional-film")]
        source = self.folder / "fictional-source.json"
        source.write_text(json.dumps(case))
        update_case(self.folder,source)
        self.app = app_for(self.folder,ORIGIN)
        self.app.testing = True
        image = io.BytesIO()
        Image.new("RGB", (3,3),"red").save(image,format="PNG")
        self.image = image.getvalue()
        with database(self.folder) as conn:
            password = generate_password_hash(PASSWORD)
            for role in ("owner","contributor","reader"):
                conn.execute("INSERT INTO users VALUES (?,?,?)",(role,password,role))
            mime,body=safe_attachment(self.image,"approved.png")
            conn.execute("INSERT INTO media VALUES (?,?,?)",("approved-demo",mime,body))
            conn.execute("INSERT INTO media VALUES (?,?,?)",("unpublished",mime,body))
            conn.execute("INSERT INTO media VALUES (?,?,?)",("fictional-film","video/mp4",b"0123456789abc"))

    def call(self, client, path, **params):
        return client.open(path,base_url=ORIGIN,**params)

    def session(self, username):
        client = self.app.test_client()
        response = self.call(client,"/api/login",method="POST",headers={"Origin":ORIGIN},
                             json={"username":username,"password":PASSWORD})
        self.assertEqual(response.status_code,200)
        self.assertIn("HttpOnly",response.headers["Set-Cookie"])
        self.assertIn("SameSite=Strict",response.headers["Set-Cookie"])
        page = self.call(client,"/")
        self.assertIn(b"Elin Vale",page.data)
        token = page.data.split(b'"csrf": "')[1].split(b'"')[0].decode()
        return client,{"Origin":ORIGIN,"X-Archive-CSRF":token}

    def test_gate_and_media(self):
        public = self.app.test_client()
        self.assertNotIn(b"Elin Vale",self.call(public,"/").data)
        for path in ("/api/edition","/api/media/approved-demo","/api/inbox","/api/inbox/1/attachment/0"):
            self.assertEqual(self.call(public,path).status_code,401)
        donor,_=self.session("contributor")
        self.assertEqual(self.call(donor,"/api/inbox").status_code,403)
        self.assertEqual(self.call(donor,"/api/inbox/1/attachment/0").status_code,403)
        self.assertEqual(self.call(donor,"/api/media/unpublished").status_code,404)
        approved=self.call(donor,"/api/media/approved-demo")
        self.assertEqual(approved.status_code,200)
        self.assertEqual(approved.mimetype,"image/jpeg")
        self.assertIn("no-store",approved.headers["Cache-Control"])
        self.assertEqual(self.call(donor,"/api/edition").status_code,200)
        partial=self.call(donor,"/api/media/fictional-film",headers={"Range":"bytes=1-4"})
        self.assertEqual((partial.status_code,partial.mimetype,partial.data),(206,"video/mp4",b"1234"))
        self.assertEqual(self.call(public,"/api/media/fictional-film").status_code,401)

    def test_corrections_and_audit(self):
        donor,d_headers=self.session("contributor")
        reader,r_headers=self.session("reader")
        owner,o_headers=self.session("owner")
        fields={"kind":"correct","context":"person:elin","message":"Fictional correction","reason":"Fictional record"}
        self.assertEqual(self.call(reader,"/api/notes",method="POST",headers=r_headers,data=fields).status_code,403)
        self.assertEqual(self.call(donor,"/api/notes",method="POST",headers={"Origin":ORIGIN},data=fields).status_code,403)
        files=dict(fields,attachment=(io.BytesIO(self.image),"fixture.png"))
        post=self.call(donor,"/api/notes",method="POST",headers=d_headers,data=files)
        self.assertEqual(post.status_code,201)
        note=post.get_json()["id"]
        reviewed=self.call(owner,"/api/inbox").get_json()[0]
        self.assertEqual((reviewed["status"],reviewed["author"],reviewed["reason"]),("new","contributor","Fictional record"))
        path=f"/api/inbox/{note}/attachment/0"
        self.assertEqual(self.call(donor,path).status_code,403)
        attached=self.call(owner,path)
        self.assertEqual(attached.status_code,200)
        self.assertIn("attachment",attached.headers["Content-Disposition"])
        for status in ("reviewed","resolved","new"):
            response=self.call(owner,f"/api/inbox/{note}/status",method="POST",headers=o_headers,json={"status":status})
            self.assertEqual(response.status_code,200)
        with database(self.folder) as conn:
            self.assertEqual([row["action"] for row in conn.execute("SELECT action FROM audit")],["reviewed","resolved","new"])
        self.assertEqual(self.call(owner,"/api/edition").get_json()["people"][0]["name"],"Elin Vale")

    def test_isolation_and_signout(self):
        reader,headers=self.session("reader")
        donor,_=self.session("contributor")
        save={"kind":"person","item":"elin","keep":True}
        self.assertEqual(self.call(reader,"/api/saved",method="POST",headers=headers,json=save).status_code,200)
        self.assertEqual(self.call(reader,"/api/saved").get_json(),[{"kind":"person","item":"elin"}])
        self.assertEqual(self.call(donor,"/api/saved").get_json(),[])
        self.assertEqual(self.call(reader,"/api/preference",method="POST",headers=headers,json={"person":"ada"}).status_code,200)
        self.assertIn(b'"preferred": "ada"',self.call(reader,"/").data)
        self.assertIn(b'"preferred": null',self.call(donor,"/").data)
        self.assertEqual(self.call(reader,"/api/logout",method="POST",headers=headers,json={}).status_code,200)
        self.assertEqual(self.call(reader,"/api/saved").status_code,401)

    def test_invalid_request(self):
        donor,headers=self.session("contributor")
        data={"kind":"correct","context":"person:missing","message":"Fictional note","reason":"Fixture"}
        self.assertEqual(self.call(donor,"/api/notes",method="POST",headers=headers,data=data).status_code,400)
        data["context"]="person:elin"
        data["reason"]=""
        self.assertEqual(self.call(donor,"/api/notes",method="POST",headers=headers,data=data).status_code,400)
        data["reason"]="Fixture"
        data["attachment"]=(io.BytesIO(b"invalid"),"fixture.png")
        self.assertEqual(self.call(donor,"/api/notes",method="POST",headers=headers,data=data).status_code,400)
        self.assertEqual(self.call(donor,"/api/notes",method="POST",headers=dict(headers,Origin="https://other.example"),
                                   data={"message":"Fixture"}).status_code,403)


if __name__ == "__main__":
    unittest.main()
