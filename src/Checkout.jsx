import { useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, CheckCircle2, MapPin, Package, ShieldCheck } from "lucide-react";
import { products } from "./data";
import { api } from "./api";
import { useAuth } from "./AuthContext";

const money = value => new Intl.NumberFormat("en-IN", { style:"currency", currency:"INR", maximumFractionDigits:0 }).format(value);

export function Checkout({ cart, setCart, onNotify }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const couponCode = searchParams.get("coupon") || "";
  const [address, setAddress] = useState({ name:"", phone:"", line1:"", city:"", state:"", pincode:"" });
  const [payment, setPayment] = useState("Cash on Delivery");
  const [placed, setPlaced] = useState(false);
  const [serverOrder, setServerOrder] = useState(null);
  const selected = useMemo(() => cart.filter(line => line.selected !== false && products.some(p => p.id === line.productId)), [cart]);
  const rows = selected.map(line => ({ line, product: products.find(p => p.id === line.productId) }));
  const subtotal = rows.reduce((sum, row) => sum + row.product.price * row.line.quantity, 0);
  const mrp = rows.reduce((sum, row) => sum + row.product.mrp * row.line.quantity, 0);
  const delivery = user ? 0 : (subtotal >= 999 || subtotal === 0 ? 0 : 49);
  const couponDiscount = !user && couponCode === "STYLE10" ? Math.min(Math.round(subtotal * 0.1), 500) : 0;
  const platformFee = user ? 0 : (rows.length ? 19 : 0);
  const total = Math.max(0, subtotal - couponDiscount + delivery + platformFee);
  const update = (key, value) => setAddress(current => ({ ...current, [key]: value }));
  const submit = async event => {
    event.preventDefault();
    if (!rows.length) return onNotify("Select at least one cart item to continue.");

    if (user) {
      if (selected.length !== cart.length || rows.some(({ line }) => !line.serverItemId)) {
        return onNotify("Please sync your full account cart before creating an order. Select all items and try again.");
      }
      try {
        const savedAddress = await api.post("/addresses", {
          recipient_name: address.name,
          phone_number: address.phone,
          address_line1: address.line1,
          city: address.city,
          state: address.state,
          postal_code: address.pincode,
          country_code: "IN",
          is_default: true
        });
        const order = await api.post("/orders/checkout", { address_id: savedAddress.id });
        setServerOrder(order);
        setCart([]);
        setPlaced(true);
      } catch (error) {
        onNotify(error.message || "We could not create your order. Please check your address and cart.");
      }
      return;
    }

    const order = {
      id: "AUD-" + Date.now().toString().slice(-8),
      createdAt: new Date().toISOString(),
      status: "Order placed — demo",
      address,
      paymentMethod: payment,
      subtotal,
      delivery,
      couponCode: couponCode || null,
      couponDiscount,
      platformFee,
      total,
      items: rows.map(({line, product}) => ({
        productId: product.id, productName: product.name, brand: product.brand,
        quantity: line.quantity, size: line.size, color: line.color,
        creatorId: line.creatorId || null, outfitId: line.outfitId || null,
        outfitTitle: line.outfitTitle || null, unitPrice: product.price
      }))
    };
    try {
      const history = JSON.parse(localStorage.getItem("audegency-orders") || "[]");
      localStorage.setItem("audegency-orders", JSON.stringify([order, ...history]));
    } catch (error) {
      return onNotify("Could not save this demo order on this device.");
    }
    const purchasedIds = new Set(selected.map(line => line.lineId));
    setCart(current => current.filter(line => !purchasedIds.has(line.lineId)));
    setPlaced(true);
  };

  if (placed) {
    const orderHistory = JSON.parse(localStorage.getItem("audegency-orders") || "[]");
    const latest = orderHistory[0];
    return <main className="content checkout-page">
      <section className="checkout-success">
        <CheckCircle2 size={54}/>
        <h1>{serverOrder ? "Order created" : "Order preview created!"}</h1>
        <p>{serverOrder ? <>Your order <b>{serverOrder.order_number}</b> has been created with status <b>{serverOrder.status}</b>. Payment status: <b>{serverOrder.payment_status}</b>. No payment has been collected yet.</> : <>Your demo order <b>{latest?.id}</b> has been saved on this device. No payment was collected and no real shipment has been created.</>}</p>
        <div><span>Order total</span><b>{money(serverOrder?.grand_total || latest?.total || total)}</b></div>
        <button className="button pink" onClick={() => navigate("/explore")}>Continue shopping <ArrowRight size={16}/></button>
      </section>
    </main>;
  }

  if (!rows.length) return <main className="content checkout-page">
    <section className="checkout-empty"><Package size={42}/><h1>No selected items</h1><p>Return to your cart and select the items you want to check out.</p><Link className="button pink" to="/cart">Back to cart</Link></section>
  </main>;

  return <main className="content checkout-page">
    <div className="checkout-breadcrumb"><Link to="/cart"><ArrowLeft size={15}/> Back to cart</Link><span>Checkout</span></div>
    <header className="checkout-heading"><span className="eyebrow">AUDEGENCY CHECKOUT</span><h1>Complete your order</h1><p>Review your delivery details and order summary.</p></header>
    <div className="checkout-layout">
      <form className="checkout-form panel" onSubmit={submit}>
        <section>
          <h2><MapPin size={19}/> Delivery address</h2>
          <div className="checkout-fields">
            <label>Full name<input required autoComplete="name" value={address.name} onChange={e=>update("name",e.target.value)} placeholder="Name"/></label>
            <label>Mobile number<input required inputMode="numeric" pattern="[0-9]{10}" maxLength={10} autoComplete="tel" value={address.phone} onChange={e=>update("phone",e.target.value.replace(/\D/g,""))} placeholder="10-digit mobile number"/></label>
            <label className="wide">Address<input required autoComplete="street-address" value={address.line1} onChange={e=>update("line1",e.target.value)} placeholder="House number, street, area"/></label>
            <label>City<input required autoComplete="address-level2" value={address.city} onChange={e=>update("city",e.target.value)} placeholder="City"/></label>
            <label>State<input required autoComplete="address-level1" value={address.state} onChange={e=>update("state",e.target.value)} placeholder="State"/></label>
            <label>PIN code<input required inputMode="numeric" pattern="[0-9]{6}" maxLength={6} autoComplete="postal-code" value={address.pincode} onChange={e=>update("pincode",e.target.value.replace(/\D/g,""))} placeholder="6-digit PIN code"/></label>
          </div>
        </section>
        <section>
          <h2><ShieldCheck size={19}/> Payment method</h2>
          {user ? <p className="checkout-disclaimer">A pending payment intent will be created. Payment collection is not enabled yet.</p> : <><label className="checkout-payment"><input type="radio" checked={payment==="Cash on Delivery"} onChange={()=>setPayment("Cash on Delivery")}/> Cash on Delivery <span>Demo selection</span></label><label className="checkout-payment disabled"><input type="radio" disabled/> Online payment <span>Payment gateway not connected</span></label></>}
        </section>
        <button className="button pink checkout-place" type="submit">{user ? "Create order (payment pending)" : "Place demo order"} <ArrowRight size={17}/></button>
        <p className="checkout-disclaimer">{user ? "The order is created by the backend with stock reservation. Payment remains pending until a verified payment gateway is connected." : "This is a frontend demonstration. Sign in to create an order through the backend."}</p>
      </form>
      <aside className="checkout-summary panel">
        <h2>Order summary ({rows.length} products)</h2>
        <div className="checkout-order-items">{rows.map(({line,product})=><article key={line.lineId}>
          <img src={product.image} alt={product.name}/>
          <div><b>{product.brand}</b><span>{product.name}</span><small>Qty {line.quantity} · Size {line.size || "—"} · {line.color || "As shown"}</small>
          {line.outfitId && <small className="checkout-attribution">Creator: @{line.creatorId || "unknown"} · Outfit: {line.outfitId}</small>}</div>
          <strong>{money(product.price * line.quantity)}</strong>
        </article>)}</div>
        <div className="checkout-totals"><div><span>MRP</span><b>{money(mrp)}</b></div><div><span>Product discount</span><b className="saving">−{money(mrp-subtotal)}</b></div><div><span>Coupon {couponCode ? "(" + couponCode + ")" : ""}</span><b className="saving">−{money(couponDiscount)}</b></div><div><span>Platform fee</span><b>{money(platformFee)}</b></div><div><span>Delivery</span><b>{delivery ? money(delivery) : "Free"}</b></div><div className="grand"><span>Total payable</span><strong>{money(total)}</strong></div></div>
      </aside>
    </div>
  </main>;
}
