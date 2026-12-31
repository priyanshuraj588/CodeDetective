from fastapi import FastAPI
from pricing import discount_total
app = FastAPI()


def checkout(cart, coupon):
    return discount_total(sum(cart), coupon)


@app.post("/orders")
def place_order(cart, coupon):
    return checkout(cart, coupon)
