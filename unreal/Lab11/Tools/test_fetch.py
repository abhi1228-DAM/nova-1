import unittest
from fetch import parse


class Commands(unittest.TestCase):
    def test_requests(self):
        for text, expected in [
            ('Bring me the red bottle.', 1), ('retrieve an amber cube', 0),
            ('Please get the white ball!', 2), ('Fetch the ball', 2),
            ('Retrieve the cube', 0), ('Pick up the red bottle', 1),
            (' PICK UP   the sphere ', 2), ('fetch a block please', 0)
        ]:
            with self.subTest(text=text):
                self.assertEqual(parse(text), expected)

    def test_refusals(self):
        for text in ['', 'fetch both', 'do not fetch the bottle', 'get the blue bottle',
                     'get a cube and a sphere', 'fetch bottle; exit', 'throw the cube']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse(text)
