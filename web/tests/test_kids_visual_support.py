"""Visual assertions must retry the actual condition, not click again."""
import unittest
from unittest.mock import patch
from kids_visual_support import visual_check, visual_expect


class Page:
    def __init__(self):self.waits=0
    def wait_for_timeout(self, ms):self.waits+=1


class TestVisualSupport(unittest.TestCase):
    def test_transient_value_is_retried_and_final_sample_returned(self):
        p=Page();values=iter([56,56,154,154]);reads=[]
        def check():
            v=next(values);reads.append(v);assert v>=120,v;return v
        self.assertEqual(visual_check(p,check),154)
        self.assertEqual(reads,[56,56,154,154])
        self.assertEqual(p.waits,3)

    def test_permanent_defect_is_not_hidden(self):
        p=Page()
        with patch('kids_visual_support.time.monotonic',side_effect=[0,1]):
            with self.assertRaisesRegex(AssertionError,'bad edge'):
                visual_check(p,lambda: self.assertTrue(False,'bad edge'),timeout=1)

    def test_one_transient_success_is_not_enough(self):
        p=Page();values=iter([True,False,True,True])
        visual_expect(p,lambda:next(values));self.assertEqual(p.waits,3)
