from main import calculate_exposure, route_dispute


def test_code_defect_precedence():
    route, _ = route_dispute(1500, True)
    assert route == "ENGINEERING"


def test_five_thousand_engineering_threshold():
    route, _ = route_dispute(5000, False)
    assert route == "ENGINEERING"


def test_below_threshold_finance():
    route, _ = route_dispute(4999.99, False)
    assert route == "FINANCE"


def test_exposure_calculation_has_components():
    result = calculate_exposure("INV-20041", {"reason_code":"PRICING"})
    assert set(result["components"]) == {"discountVarianceUsd", "rebateVarianceUsd", "taxVarianceUsd"}
