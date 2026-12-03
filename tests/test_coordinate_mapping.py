from airtouch.coordinate_mapper import CoordinateMapper


def test_center_maps_to_center():
    mapper = CoordinateMapper(1000, 500, margin_x=0.1, margin_y=0.1)
    assert mapper.map_point(0.5, 0.5) == (500, 250)


def test_edges_clamp_to_active_area():
    mapper = CoordinateMapper(1000, 500, margin_x=0.1, margin_y=0.1)
    assert mapper.map_point(0.0, 0.0) == (0, 0)
    assert mapper.map_point(1.0, 1.0) == (999, 499)


def test_mapper_rejects_invalid_dimensions():
    try:
        CoordinateMapper(0, 500)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected invalid screen dimensions to raise ValueError")
