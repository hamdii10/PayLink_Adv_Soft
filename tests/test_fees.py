from app.fees import FixedFee, PercentageFee, TieredFee, PromotionFee, cents

def test_exact_money_and_fixed_fee():
    assert cents("350.00") == 35000
    assert FixedFee(250).calculate(35000) == 250

def test_percentage_fee_minimum_and_rounding():
    assert PercentageFee("1.5", 100).calculate(500) == 100
    assert PercentageFee("1.5", 100).calculate(10000) == 150
    assert PercentageFee("1.5", 100).calculate(10001) == 150

def test_tiered_and_promotion_fee():
    assert TieredFee(20000, 200, 400).calculate(20000) == 200
    assert TieredFee(20000, 200, 400).calculate(20001) == 400
    assert PromotionFee(FixedFee(250), True).calculate(5000) == 0
    assert PromotionFee(FixedFee(250), False).calculate(5000) == 250
