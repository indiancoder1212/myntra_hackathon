import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Check, ChevronDown, Heart, Info, Minus, Plus, ShieldCheck, ShoppingBag, Tag, Trash2, Truck, RefreshCw } from "lucide-react";
import { products } from "./data";
import { useAuth } from "./AuthContext";
import "./cart.css";

const money = value => new Intl.NumberFormat("en-IN", { style:"currency", currency:"INR", maximumFractionDigits:0 }).format(value);

export function Cart({ cart, setCart, favorites, toggleFavorite, onNotify, onRemoveItem, onUpdateItem }) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [couponOpen, setCouponOpen] = useState(false);
  const [coupon, setCoupon] = useState("");
  const [appliedCoupon, setAppliedCoupon] = useState("");
  const [showCreatorInfo, setShowCreatorInfo] = useState(false);
  const validItems = cart.filter(line => products.some(p => p.id === line.productId));
  const selected = validItems.filter(line => line.selected !== false);
  const itemTotal = selected.reduce((sum,line) => sum + products.find(p=>p.id===line.productId).price * line.quantity,0);
  const mrpTotal = selected.reduce((sum,line) => sum + products.find(p=>p.id===line.productId).mrp * line.quantity,0);
  const discount = mrpTotal-itemTotal;
  const couponDiscount = !user && appliedCoupon === "STYLE10" ? Math.min(Math.round(itemTotal*.1),500) : 0;
  const delivery = user ? 0 : (itemTotal >= 999 || itemTotal === 0 ? 0 : 49);
  const platformFee = user ? 0 : (selected.length ? 19 : 0);
  const total = Math.max(0,itemTotal-couponDiscount+delivery+platformFee);
  const allSelected = validItems.length>0 && validItems.every(line=>line.selected!==false);
  const grouped = useMemo(() => {
    const groups = {};
    selected.forEach(line => { if(line.outfitId){const key=line.outfitId;groups[key] ||= {outfitId:key,creatorId:line.creatorId||"community creator",count:0};groups[key].count++;} });
    return Object.values(groups);
  },[selected]);
  const update = async (id, patch) => {
    const line = cart.find(item => item.lineId === id);
    if (!line) return;
    const nextPatch = { ...patch };
    if (Object.prototype.hasOwnProperty.call(patch, "quantity")) {
      nextPatch.quantity = Math.max(1, Math.min(10, Number(patch.quantity) || 1));
      if (line.serverItemId && onUpdateItem && !(await onUpdateItem(line, nextPatch.quantity))) return;
    }
    setCart(old => old.map(item => item.lineId === id ? { ...item, ...nextPatch } : item));
  };
  const remove = async id => {
    const line = cart.find(item => item.lineId === id);
    if (!line) return;
    if (line.serverItemId && onRemoveItem && !(await onRemoveItem(line))) return;
    setCart(old => old.filter(item => item.lineId !== id));
  };
  const removeSelected = async () => {
    const targets = validItems.filter(line => line.selected !== false);
    const removedIds = [];
    for (const line of targets) {
      if (!line.serverItemId || !onRemoveItem || await onRemoveItem(line)) {
        removedIds.push(line.lineId);
      }
    }
    const ids = new Set(removedIds);
    setCart(old => old.filter(line => !ids.has(line.lineId)));
  };
  const toggleAll = () => setCart(old=>old.map(line=>({...line,selected:!allSelected})));
  const applyCoupon = () => {
    if (user) { setAppliedCoupon(""); onNotify("Coupons are preview-only and are not applied to account orders in this demo."); return; }
    const code=coupon.trim().toUpperCase();
    if(code==="STYLE10"){setAppliedCoupon(code);onNotify("STYLE10 applied — 10% off eligible items.");}
    else onNotify("That coupon code isn't valid in this demo.");
  };
  const recommendations = products.filter(p=>!validItems.some(line=>line.productId===p.id)).slice(0,4);

  return <div className="content cart-page">
    <div className="cart-breadcrumb"><Link to="/">Home</Link><span>›</span><b>Cart</b></div>
    <div className="cart-title-row"><div className="cart-title-icon"><ShoppingBag/></div><h1>Your Cart</h1><span>({validItems.reduce((n,line)=>n+line.quantity,0)} Items)</span></div>
    {validItems.length===0 ? <section className="cart-empty"><ShoppingBag size={42}/><h2>Your bag is waiting for something great</h2><p>Explore the latest styles and add your favourites here.</p><Link className="button pink" to="/explore">Explore Collection <ArrowRight size={16}/></Link></section> : <>
      <div className="cart-layout">
        <section className="cart-left-column">
          <div className="cart-items-card">
            <div className="cart-select-all"><label><input type="checkbox" checked={allSelected} onChange={toggleAll} disabled={Boolean(user)}/> <b>Select All</b></label><button onClick={removeSelected}><Trash2 size={17}/> Remove Selected</button></div>
            {validItems.map(line=>{
              const product=products.find(p=>p.id===line.productId);
              return <article className={"cart-line "+(line.selected===false?"unselected":"")} key={line.lineId}>
                <label className="cart-check"><input type="checkbox" checked={line.selected!==false} onChange={e=>update(line.lineId,{selected:e.target.checked})} disabled={Boolean(user)}/></label>
                <Link className="cart-product-image" to={"/product/"+product.id}><img src={product.image} alt={product.name}/></Link>
                <div className="cart-product-copy">
                  <b>{product.brand}</b><Link to={"/product/"+product.id}>{product.name}</Link>
                  <span>Color: {line.color||"As shown"} <i/> Size: {line.size||"M"}</span>
                  {line.outfitId && <button className="cart-attribution" onClick={()=>navigate("/outfit/"+line.outfitId)}><span>▱</span> From Community Look: {line.outfitTitle||line.outfitId}</button>}
                  <div className="cart-mobile-price"><b>{money(product.price)}</b><del>{money(product.mrp)}</del></div>
                </div>
                <div className="cart-line-price"><b>{money(product.price*line.quantity)}</b><del>{money(product.mrp*line.quantity)}</del><span>{Math.round((1-product.price/product.mrp)*100)}% OFF</span></div>
                <div className="cart-line-actions">
                  <div className="cart-quantity"><button aria-label="Decrease quantity" onClick={()=>line.quantity>1?update(line.lineId,{quantity:line.quantity-1}):remove(line.lineId)}><Minus size={15}/></button><b>{line.quantity}</b><button aria-label="Increase quantity" onClick={()=>update(line.lineId,{quantity:line.quantity+1})}><Plus size={15}/></button></div>
                  <button className={"cart-wishlist "+(favorites.includes(product.id)?"active":"")} onClick={()=>toggleFavorite(product.id)} aria-label="Move to wishlist"><Heart size={21} fill={favorites.includes(product.id)?"currentColor":"none"}/></button>
                  <button className="cart-remove" onClick={()=>remove(line.lineId)} aria-label="Remove item"><Trash2 size={20}/></button>
                </div>
              </article>;
            })}
          </div>
          {grouped.map(group=><section className="cart-complete-look" key={group.outfitId}><div className="cart-stack-icon">▱</div><div><b>This is a Complete Look!</b><p>{group.count} items from @{group.creatorId}. Your purchase keeps the creator and outfit reference attached.</p></div><button onClick={()=>navigate("/outfit/"+group.outfitId)}>View Outfit <ArrowRight size={15}/></button></section>)}
          <section className="cart-recommendations"><div className="cart-section-title"><h2>You May Also Like</h2><Link to="/explore">Explore more <ArrowRight size={14}/></Link></div><div className="cart-recommendation-grid">{recommendations.map(product=><article key={product.id}><Link to={"/product/"+product.id}><img src={product.image} alt={product.name}/></Link><b>{product.brand}</b><span>{product.name}</span><strong>{money(product.price)}</strong><button onClick={()=>onNotify("Open the product to choose a size before adding it.")}>View item</button></article>)}</div></section>
        </section>
        <aside className="cart-right-column">
          <section className="cart-summary-card"><h2>Order Summary</h2><div className="cart-summary-body">
            <div><span>Items ({selected.reduce((n,line)=>n+line.quantity,0)})</span><b>{money(itemTotal)}</b></div>
            <div><span>Discount</span><b className="cart-green">−{money(discount)}</b></div>
            {couponDiscount>0&&<div><span>Coupon ({appliedCoupon})</span><b className="cart-green">−{money(couponDiscount)}</b></div>}
            <div><span>Platform Fee <button className="cart-info" onClick={()=>setShowCreatorInfo(!showCreatorInfo)} aria-label="About platform fee"><Info size={14}/></button></span><b>{money(platformFee)}</b></div>
            {showCreatorInfo&&<p className="cart-fee-note">A small platform fee helps support secure checkout and order services.</p>}
            <div><span>Delivery</span><b className={delivery===0?"cart-green":""}>{delivery===0?"Free":money(delivery)}</b></div>
            <div className="cart-total"><b>Total Amount</b><strong>{money(total)}</strong></div>
            {discount+couponDiscount>0&&<div className="cart-savings"><Tag size={16}/> You save {money(discount+couponDiscount)}</div>}
            <button className="button pink cart-checkout" disabled={!selected.length || (Boolean(user) && !allSelected)} onClick={()=>navigate("/checkout" + (appliedCoupon ? "?coupon=" + encodeURIComponent(appliedCoupon) : ""))}>Proceed to Checkout <ArrowRight size={17}/></button>
            {user ? <small className="cart-fee-note">Coupon codes are preview-only in this account checkout demo.</small> : <><button className="cart-coupon-toggle" onClick={()=>setCouponOpen(!couponOpen)}><Tag size={17}/> Apply Coupon <ChevronDown size={16}/></button>{couponOpen&&<div className="cart-coupon-form"><input value={coupon} onChange={e=>setCoupon(e.target.value)} placeholder="Enter coupon code"/><button onClick={applyCoupon}>Apply</button><small>Try STYLE10 for 10% off (up to ₹500).</small></div>}</> }
          </div></section>
          <section className="cart-promises"><div><Truck/><span><b>Free Delivery</b><small>On orders above ₹999</small></span></div><div><RefreshCw/><span><b>Easy Returns</b><small>Within 7 days, subject to policy</small></span></div><div><ShieldCheck/><span><b>Secure Payment</b><small>Payment integration pending</small></span></div><div><Check/><span><b>Genuine Products</b><small>From verified brand listings</small></span></div></section>
        </aside>
      </div>
    </>}
  </div>;
}
