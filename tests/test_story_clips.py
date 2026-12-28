import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
import wave

from tools import story_clips as clips


@unittest.skipUnless(shutil.which("ffmpeg"), "Requires FFmpeg")
class Interviews(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.audio = self.folder/"original.wav"
        self.out = self.folder/"review"
        self.frames = b"".join(struct.pack("<h", value)*8000 for value in (100, 200, 300, 400))
        with wave.open(str(self.audio), "wb") as f:
            f.setparams((1,2,8000,0,"NONE",""))
            f.writeframes(self.frames)
        self.log = dict(interview="i1", sha256=clips.fingerprint(self.audio), private_edit_allowed=True,
                        segments=[dict(kind="research",start=0,end=1,note="private family tree"),
                                  dict(kind="story",id="one",speaker="s1",people=["p2","p3"],start=1,end=2,cut=True),
                                  dict(kind="hold",start=2,end=3),
                                  dict(kind="story",id="two",speaker="s1",people=["p4"],start=3,end=4,cut=True)])

    def export(self):
        return clips.cut(self.audio,self.log,self.out)

    def test_only_stories_preserve_voice_samples_and_subjects(self):
        manifest=self.export()
        self.assertEqual(clips.fingerprint(self.audio), self.log["sha256"])
        self.assertEqual(sorted(p.name for p in self.out.iterdir()),["clips.json","one.wav","two.wav"])
        for name,index in [("one",1),("two",3)]:
            with wave.open(str(self.out/(name+".wav")),"rb") as f:
                self.assertEqual(f.readframes(9000),self.frames[16000*index:16000*(index+1)])
        self.assertNotIn("private family tree",json.dumps(manifest))
        self.assertEqual(manifest["clips"][0]["people"],["p2","p3"])
        with self.assertRaises(ValueError):
            self.export()

    def test_no_implicit_permission_or_selection(self):
        self.log["private_edit_allowed"]=False
        with self.assertRaises(ValueError):
            self.export()
        self.log["private_edit_allowed"]=True
        for segment in self.log["segments"]:
            segment.pop("cut",None)
        with self.assertRaises(ValueError):
            self.export()

    def test_block_private_material_and_unsafe_ids(self):
        for i,entry in [(0,dict(cut=True)), (2,dict(cut=True)), (1,dict(id="../full")), (1,dict(start=.9))]:
            row = self.log["segments"][i]
            self.log["segments"][i]=dict(row,**entry)
            with self.assertRaises(ValueError):
                self.export()
            self.log["segments"][i]=row
        self.assertFalse(self.out.exists())

    def test_mismatch_or_partial_result_leaves_no_folder(self):
        self.log["segments"][-1]["end"]=8
        with self.assertRaises(ValueError):
            self.export()
        self.assertFalse(self.out.exists())
        self.log["sha256"]="wrong-recording"
        with self.assertRaises(ValueError):
            self.export()
