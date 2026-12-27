import json
import unittest
import lzma
import tokenizer_codec as bpe


def example():
    return json.dumps(dict(model=dict(type='BPE',vocab={'a':0,'！':1,'a！':2,'a！a':3},
                                     merges=['a ！','a！ a'])),ensure_ascii=False,indent=2).encode()


class TokenizerCodec(unittest.TestCase):
    def test_rebuild_unicode(self):
        data=example()
        self.assertEqual(data,bpe.decode(bpe.encode(data)))

    def test_reject(self):
        p=bpe.encode(example())
        for damaged in [p+b'junk',p[:-1],p[1:],p[:4],bpe.MAGIC+lzma.compress(b'xx')]:
            with self.assertRaises(ValueError):bpe.decode(damaged)
        with self.assertRaises(ValueError):bpe.encode(example()+b' ')
        data=bytearray(lzma.decompress(p[len(bpe.MAGIC):]))
        data[-1]=255
        with self.assertRaisesRegex(ValueError,'noncausal'):
            bpe.decode(bpe.MAGIC+lzma.compress(data))
