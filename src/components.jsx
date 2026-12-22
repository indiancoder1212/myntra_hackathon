import { ArrowRight, Crown, Heart, House, Layers3, Search, ShoppingBag, UserRound, Truck, RefreshCw, ShieldCheck, Star, Ruler } from "lucide-react";
import { Link, NavLink, useNavigate, useLocation } from "react-router-dom";
import { useAuth } from "./AuthContext";

export function Brand() {
  return <Link className="brand" to="/" aria-label="AUDEGENCY home">
    <svg viewBox="0 0 44 36" aria-hidden="true"><defs><linearGradient id="mark" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#ff3e9d"/><stop offset="1" stopColor="#ff8b35"/></linearGradient></defs><path d="M3 29 10 7c1-4 6-5 8-1l7 12-6 13c-2 3-6 3-8 0L3 18M19 31l8-24c1-4 6-4 8-1l6 8-8 17c-1 3-6 3-7 0l-6-13" fill="url(#mark)"/></svg>
    <b>AUDEGENCY</b>
  </Link>;
}

export function Header({ query, setQuery, bagCount }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAuth();
  const submit = event => {
    event.preventDefault();
    navigate(query.trim() ? "/explore?q=" + encodeURIComponent(query.trim()) : "/explore");
  };
  const nav = [
    ["Home", "/"], ["Explore", "/explore"], ["Style Studio", "/studio"],
    ["AI", "/ai"], ["Community", "/community"]
  ];
  return <header className="site-header">
    <div className="desktop-header">
      <Brand />
      <nav className="main-nav" aria-label="Main navigation">
        {nav.map(([label, to]) => <Link key={label} to={to} className={(label === "Lookbooks" ? location.pathname === "/community" && new URLSearchParams(location.search).get("tab") === "lookbooks" : label === "Community" ? location.pathname === "/community" && new URLSearchParams(location.search).get("tab") !== "lookbooks" : location.pathname === to.split("?")[0]) ? "active" : ""}>{label}</Link>)}
      </nav>
      <form className="searchbar desktop-search" onSubmit={submit}>
        <Search size={16}/><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search for products, outfits..." aria-label="Search"/>
      </form>
      <div className="header-icons">
        <button aria-label="Wishlist" onClick={() => navigate("/explore?view=wishlist")}><Heart/></button>
        <button className="bag-icon" aria-label="Shopping bag" onClick={() => navigate("/cart")}><ShoppingBag/>{bagCount > 0 && <i>{bagCount}</i>}</button>
        <button aria-label="Smart Fit Advisor" title="Smart Fit Advisor" onClick={() => navigate("/smart-fit")}><Ruler/></button>
        <button aria-label={user ? "Profile" : "Sign in"} title={user ? "Profile" : "Sign in"} onClick={() => navigate(user ? "/profile" : "/login")}><UserRound/></button>
      </div>
    </div>
    <div className="mobile-header">
      <div className="mobile-top"><Brand/><div className="header-icons">
        <button aria-label="Wishlist" onClick={() => navigate("/explore?view=wishlist")}><Heart/></button>
        <button className="bag-icon" aria-label="Bag" onClick={() => navigate("/cart")}><ShoppingBag/>{bagCount > 0 && <i>{bagCount}</i>}</button>
        <button aria-label="Smart Fit Advisor" title="Smart Fit Advisor" onClick={() => navigate("/smart-fit")}><Ruler/></button>
        <button aria-label={user ? "Profile" : "Sign in"} title={user ? "Profile" : "Sign in"} onClick={() => navigate(user ? "/profile" : "/login")}><UserRound/></button>
      </div></div>
      <form className="searchbar mobile-search" onSubmit={submit}>
        <Search size={16}/><input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search for products, outfits..." aria-label="Search"/>
        <button aria-label="Submit search"><Search size={16}/></button>
      </form>
    </div>
  </header>;
}

export function BottomNav() {
  const items = [["Home","/",House],["Explore","/explore",Search],["Style Studio","/studio",Layers3],["Community","/community",Crown],["Profile","/profile",UserRound]];
  return <nav className="bottom-nav" aria-label="Mobile navigation">
    {items.map(([label,to,Icon]) => <NavLink key={label} to={to} end={label === "Home"} className={({isActive}) => isActive ? "selected" : ""}><Icon size={22}/><span>{label}</span></NavLink>)}
  </nav>;
}

export function Footer() {
  return <footer className="footer">
    <div className="footer-brand"><Brand/><p>Your Style. Your Story.</p></div>
    <div className="footer-links"><b>Quick Links</b><Link to="/">Home</Link><Link to="/explore">Explore</Link><Link to="/studio">Style Studio</Link><Link to="/community">Community</Link></div>
    <div className="footer-links"><b>Support</b><a href="#help">Help Center</a><a href="#faq">FAQs</a><a href="#contact">Contact Us</a><a href="#terms">Terms of Service</a></div>
    <div className="footer-connect"><b>Stay Connected</b><p>Join our fashion community</p><form onSubmit={event => {event.preventDefault(); window.alert("Thanks for joining the AUDEGENCY updates list preview.");}}><input type="email" placeholder="Enter your email" aria-label="Email address" required/><button>Subscribe</button></form></div>
    <small className="footer-copy">© {new Date().getFullYear()} AUDEGENCY. All rights reserved.</small>
  </footer>;
}

export function Benefits() {
  const items = [[Truck,"Fast Delivery","Across India"],[RefreshCw,"Easy Returns","& Exchanges"],[ShieldCheck,"Secure Payments","100% Safe"],[Crown,"Premium Benefits","Exclusive outfits, early access & more"]];
  return <section className="benefits" aria-label="Shopping benefits">{items.map(([Icon,title,desc],i) => <div className="benefit" key={title}><Icon className={i === 3 ? "gold" : ""}/><div><b>{title}</b><span>{desc}</span></div></div>)}</section>;
}

export function SectionHeading({ title, subtitle, action, onAction }) {
  return <div className="section-heading"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action && <button onClick={onAction}>{action} <ArrowRight size={14}/></button>}</div>;
}

const inr = value => new Intl.NumberFormat("en-IN", {style:"currency",currency:"INR",maximumFractionDigits:0}).format(value);

export function ProductCard({ product, favorite, onFavorite, onAdd, compact = false }) {
  return <article className={"product-card" + (compact ? " compact" : "")}>
    <div className="product-photo"><Link to={"/product/"+product.id} aria-label={"View "+product.name}><img src={product.image} alt={product.name} loading="lazy"/></Link>
      {product.badge && <span className={product.badge === "Bestseller" ? "badge dark" : "badge"}>{product.badge}</span>}
      <button className={"heart" + (favorite ? " liked" : "")} onClick={() => onFavorite(product.id)} aria-label={favorite ? "Remove from wishlist" : "Add to wishlist"}><Heart size={18} fill={favorite ? "currentColor" : "none"}/></button>
    </div>
    <div className="product-info"><b>{product.brand}</b><Link className="product-name-link" to={"/product/"+product.id}>{product.name}</Link><div className="price"><strong>{inr(product.price)}</strong><del>{inr(product.mrp)}</del></div><div className="rating"><span><Star size={12} fill="currentColor"/> {product.rating}</span><small>({product.reviews})</small><button onClick={() => onAdd(product)} aria-label={"Add " + product.name + " to bag"}><ShoppingBag size={18}/></button></div></div>
  </article>;
}

export function Promo({ fit = false, to = "/studio", image, title, description, cta }) {
  return <article className={"promo" + (fit ? " fit" : "")}><div className="promo-copy"><div className="promo-title"><span>{fit ? "◉" : "▱"}</span><h3>{title}</h3></div><p>{description}</p><Link className="button dark small" to={to}>{cta} <ArrowRight size={14}/></Link></div><img src={image} alt="" loading="lazy"/></article>;
}
