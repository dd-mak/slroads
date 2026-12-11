import base64
import unittest

from build_school_access import barrier, direction, distance_on_edge, pack_edges, shortest


def edge(a, b, length=100, ab=True, ba=True):
    return ((a, 0, 0), (b, length, 0), length, ab, ba)


class SchoolRoutingTests(unittest.TestCase):
    def test_walk_permissions_preserve_foot_overrides(self):
        self.assertEqual(direction({"highway":"motorway"}), (False, False))
        self.assertEqual(direction({"highway":"steps", "access":"private"}), (False, False))
        self.assertEqual(direction({"highway":"path", "access":"private", "foot":"designated"}), (True, True))
        self.assertEqual(direction({"highway":"residential", "oneway":"yes"}), (True, True))
        self.assertEqual(direction({"highway":"path", "oneway:foot":"-1"}), (False, True))
        self.assertEqual(direction({"highway":"footway", "foot":"no"}), (False, False))

    def test_hard_barrier_and_gate(self):
        self.assertTrue(barrier({"barrier":"wall"}))
        self.assertTrue(barrier({"barrier":"gate", "locked":"yes"}))
        self.assertFalse(barrier({"barrier":"gate"}))
        self.assertFalse(barrier({"barrier":"block", "foot":"yes"}))

    def test_shortest_to_school_and_same_edge_connectors(self):
        edges = [edge(1,2),edge(2,3),edge(4,5)]
        # School 0 is 20m along edge 1 from node 2 + a 5m connector.
        routes = shortest(edges, [(1,0,20,5)])
        self.assertEqual(routes[1][0],125)
        self.assertEqual(routes[2][0],25)
        self.assertEqual(distance_on_edge(edges[0],.50,routes,()),75)
        self.assertEqual(distance_on_edge(edges[1],.50,routes,((20,5),)),35)
        self.assertIsNone(distance_on_edge(edges[2],.50,routes,()))

    def test_pedestrian_one_way(self):
        e = edge(1,2,ba=False)
        routes = shortest([e],[(0,0,20,5)])
        self.assertIn(1,routes)
        self.assertNotIn(2,routes)
        self.assertEqual(distance_on_edge(e,.1,routes,((20,5),)),15)
        self.assertIsNone(distance_on_edge(e,.5,routes,((20,5),)))

    def test_public_edge_encoding_round_trips(self):
        original = [
            [-13.231234, 8.499297, -13.231235, 8.499280, 0],
            [-13.291385, 8.457389, -13.281055, 8.458702, None],
            [-13.000230, 8.485321, -13.011998, 8.490430, 9483],
        ]
        values, n, shift = [], 0, 0
        for byte in base64.b64decode(pack_edges(original)):
            n |= (byte & 127) << shift
            if byte >= 128:
                shift += 7
            else:
                values.append(n)
                n = shift = 0
        x = y = 0
        result = []
        def signed(z):
            return -(z//2)-1 if z&1 else z//2
        for i in range(0, len(values), 5):
            a,b,c,d,distance = values[i:i+5]
            x, y = x + signed(a), y + signed(b)
            result.append([x/1e6,y/1e6,(x+signed(c))/1e6,(y+signed(d))/1e6,distance-1 if distance else None])
        self.assertEqual(result, sorted(original))

    def test_nearest_network_not_nearest_straight_line(self):
        edges = [edge(1,2,300), edge(2,3,300), edge(1,4,50), edge(5,6,100)]
        routes = shortest(edges,[(1,0,250,0),(2,1,40,0)])
        self.assertEqual(routes[1],(40,1))
        self.assertEqual(routes[2],(250,0))
        # Same coordinates in disconnected mock edges are never a junction.
        self.assertNotIn(5,routes)


if __name__ == "__main__":
    unittest.main()
