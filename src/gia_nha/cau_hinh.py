# Tạo stub để kiểm thử lop_co_so.py và nap.py
class CauHinhLoi(Exception):
    pass


class CauHinh:
    @classmethod
    def tu_tep(cls):
        return cls()

    def __init__(self):
        self.cot_tin_rao = [
            "name",
            "description",
            "property_type_name",
            "province_name",
            "district_name",
            "ward_name",
            "street_name",
            "project_name",
            "price",
            "area",
            "floor_count",
            "frontage_width",
            "house_depth",
            "road_width",
            "bedroom_count",
            "bathroom_count",
            "house_direction",
            "balcony_direction",
            "published_at",
        ]