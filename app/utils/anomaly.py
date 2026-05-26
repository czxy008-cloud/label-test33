from typing import Optional, Tuple


NORMAL_RANGES = {
    "weight": {"min": 30.0, "max": 200.0},
    "systolic": {"min": 80, "max": 140},
    "diastolic": {"min": 50, "max": 90},
    "blood_sugar": {"min": 3.9, "max": 6.1},
}


def check_anomaly(
    weight: Optional[float] = None,
    systolic: Optional[int] = None,
    diastolic: Optional[int] = None,
    blood_sugar: Optional[float] = None,
) -> Tuple[bool, str]:
    abnormal_flags = []

    if weight is not None:
        if weight < NORMAL_RANGES["weight"]["min"] or weight > NORMAL_RANGES["weight"]["max"]:
            abnormal_flags.append(f"体重{weight}kg超出正常范围({NORMAL_RANGES['weight']['min']}-{NORMAL_RANGES['weight']['max']}kg)")

    if systolic is not None:
        if systolic < NORMAL_RANGES["systolic"]["min"] or systolic > NORMAL_RANGES["systolic"]["max"]:
            abnormal_flags.append(f"收缩压{systolic}mmHg超出正常范围({NORMAL_RANGES['systolic']['min']}-{NORMAL_RANGES['systolic']['max']}mmHg)")

    if diastolic is not None:
        if diastolic < NORMAL_RANGES["diastolic"]["min"] or diastolic > NORMAL_RANGES["diastolic"]["max"]:
            abnormal_flags.append(f"舒张压{diastolic}mmHg超出正常范围({NORMAL_RANGES['diastolic']['min']}-{NORMAL_RANGES['diastolic']['max']}mmHg)")

    if blood_sugar is not None:
        if blood_sugar < NORMAL_RANGES["blood_sugar"]["min"] or blood_sugar > NORMAL_RANGES["blood_sugar"]["max"]:
            abnormal_flags.append(f"血糖{blood_sugar}mmol/L超出正常范围({NORMAL_RANGES['blood_sugar']['min']}-{NORMAL_RANGES['blood_sugar']['max']}mmol/L)")

    is_abnormal = len(abnormal_flags) > 0
    notes = "; ".join(abnormal_flags) if abnormal_flags else None
    return is_abnormal, notes