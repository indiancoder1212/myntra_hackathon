import { useEffect, useMemo, useState } from "react";
import { ArrowDown, ArrowRight, Bookmark, Check, Crown, Heart, Layers3, Link2, Plus, RotateCcw, Share2, ShoppingBag, Sparkles, WandSparkles, X, BarChart3, Eye, Wallet, TrendingUp, BadgeCheck, CalendarDays, CreditCard, Package, MoreHorizontal, Pencil, Archive, Trash2, Download, Users, ExternalLink, CircleDollarSign, ShieldCheck } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { ProductCard, SectionHeading } from "./components";
import { lookbooks, products } from "./data";
import { useAuth } from "./AuthContext";
import { api } from "./api";

const money = value => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(value);
const sampleLooks = [
  { name: "Pink Weekend", ids: ["mango-blazer", "levis-denim", "puma-sneakers", "caprese-bag"], tag: "Casual" },
  { name: "Festive Edit", ids: ["libas-kurta", "only-trousers", "bata-loafers", "voyage-sunglasses"], tag: "Festive" },
  { name: "After Hours", ids: ["hm-black-shirt", "only-trousers", "bata-loafers", "voyage-sunglasses"], tag: "Party" },
];

export function StyleStudio({ favorites, toggleFavorite, addToBag, onNotify }) {
  const { user } = useAuth();
  const [saving, setSaving] = useState(false);
  const [tab, setTab] = useState("Categories");
  const [category, setCategory] = useState("Tops");
  const [occasion, setOccasion] = useState("Casual");
  const [maxPrice, setMaxPrice] = useState(4999);
  const [selected, setSelected] = useState(() => { const shared = new URLSearchParams(window.location.search).get("look"); const ids = shared ? shared.split(",").filter(id => products.some(product => product.id === id)) : []; return ids.length ? ids : ["mango-blazer", "levis-denim", "puma-sneakers", "caprese-bag"]; });
  const [drafts, setDrafts] = useState(() => {
    try { return JSON.parse(localStorage.getItem("audegency-studio-drafts") || "[]"); }
    catch { return []; }
  });
  const [published, setPublished] = useState(false);
  const [previewMode, setPreviewMode] = useState("model");
  const selectedProducts = selected.map(id => products.find(product => product.id === id)).filter(Boolean);
  const total = selectedProducts.reduce((sum, product) => sum + product.price, 0);
  const filtered = useMemo(() => products.filter(product => {
    const matchesCategory = category === "Outerwear" ? product.name.toLowerCase().includes("blazer") : category === "Tops" ? ["Tops", "Ethnic"].includes(product.category) : category === "Accessories" ? ["Accessories", "Bags"].includes(product.category) : product.category === category;
    return matchesCategory && product.occasion.includes(occasion) && product.price <= maxPrice;
  }), [category, maxPrice, occasion]);

  const addPiece = product => {
    const slot = category === "Outerwear" ? "Tops" : category;
    const sameSlot = selectedProducts.find(item => (item.category === "Ethnic" ? "Tops" : item.category) === slot);
    setSelected(current => sameSlot ? current.map(id => id === sameSlot.id ? product.id : id) : [...current, product.id]);
    setPublished(false);
    onNotify(product.name + " added to your look");
  };
  const removePiece = id => setSelected(current => current.filter(item => item !== id));
  const applyPreset = look => {
    setSelected(look.ids);
    setTab("Categories");
    setPublished(false);
    onNotify(look.name + " applied to your studio");
  };
  const makeServerOutfit = async (visibility) => {
    const apiProducts = selectedProducts.map(product => ({ product, productId: product.apiId }));
    if (apiProducts.some(item => !item.productId)) {
      throw new Error("Some selected items are preview-only. Load products from the backend catalog before publishing.");
    }
    const outfit = await api.post("/outfits", {
      title: "My " + occasion + " Look",
      description: "Created in AUDEGENCY Style Studio",
      visibility,
      access_tier: "free",
      cover_image_url: selectedProducts[0]?.image || null
    });
    await Promise.all(apiProducts.map(({ product, productId }, index) => {
      const slot = ["Tops", "Ethnic"].includes(product.category) ? "top"
        : product.category === "Outerwear" ? "outerwear"
        : product.category === "Bottoms" ? "bottom"
        : product.category === "Footwear" ? "footwear"
        : ["Accessories", "Bags"].includes(product.category) ? "accessory" : "other";
      const variant = product.variants?.[0];
      return api.post("/outfits/" + outfit.id + "/items", {
        product_id: productId,
        ...(variant?.id ? { variant_id: variant.id } : {}),
        slot,
        sort_order: index
      });
    }));
    return outfit;
  };
  const saveDraft = async () => {
    if (!selectedProducts.length) return onNotify("Add at least one piece before saving");
    if (saving) return;
    setSaving(true);
    try {
      let serverId = null;
      if (user) {
        const outfit = await makeServerOutfit("private");
        serverId = outfit.id;
      }
      const next = [{ id: serverId || Date.now(), serverId, name: "My " + occasion + " Look", productIds: selected, total, occasion, savedAt: new Date().toISOString() }, ...drafts].slice(0, 8);
      setDrafts(next);
      localStorage.setItem("audegency-studio-drafts", JSON.stringify(next));
      onNotify(user ? "Outfit draft saved to your account." : "Outfit draft saved on this device. Sign in to sync it.");
    } catch (error) {
      onNotify(error.message || "Could not save your outfit draft.");
    } finally {
      setSaving(false);
    }
  };
  const publishLook = async () => {
    if (!selectedProducts.length) return onNotify("Add at least one piece before publishing");
    if (!user) return onNotify("Sign in to publish your outfit to the AUDEGENCY community.");
    if (saving) return;
    setSaving(true);
    try {
      const outfit = await makeServerOutfit("public");
      await api.post("/outfits/" + outfit.id + "/publish", {});
      await api.post("/community/posts", { caption: "My " + occasion + " look, created in AUDEGENCY Style Studio.", outfit_id: outfit.id });
      const entry = { id: outfit.id, serverId: outfit.id, title: "My " + occasion + " Look", name: "My " + occasion + " Look", creator: user.username || user.email || "you", productIds: selected, total, occasion, image: selectedProducts[0]?.image || "", publishedAt: new Date().toISOString(), status: "Published", views: 0, saves: 0, purchases: 0 };
      const creatorLooks = JSON.parse(localStorage.getItem("audegency-creator-looks") || "[]");
      localStorage.setItem("audegency-creator-looks", JSON.stringify([entry, ...creatorLooks.filter(look => look.id !== entry.id)]));
      setPublished(true);
      onNotify("Your outfit was published to the AUDEGENCY community.");
    } catch (error) {
      onNotify(error.message || "Could not publish your outfit. Check the selected products and try again.");
    } finally {
      setSaving(false);
    }
  };

  return <div className="content new-page studio-page">
    <section className="feature-hero studio-hero">
      <div className="feature-hero-copy">
        <span className="eyebrow">YOUR CREATIVE SPACE</span>
        <h1>Style <em>Studio</em></h1>
        <h2>Mix. Match. Express.</h2>
        <p>Create outfits, explore combinations and share your unique style with the AUDEGENCY community.</p>
        <button className="button dark" onClick={() => document.getElementById("studio-workbench")?.scrollIntoView({ behavior: "smooth" })}>Start Designing <ArrowRight size={16}/></button>
      </div>
      <img src="https://images.unsplash.com/photo-1529139574466-a303027c1d8b?auto=format&fit=crop&w=1300&q=90" alt="Fashion editorial models" />
      <span className="hero-script">Your Style.<br/>Your Rules.</span>
    </section>

    <section className="studio-workbench" id="studio-workbench">
      <aside className="studio-picker panel">
        <Link className="studio-creator-entry" to="/creator-studio"><span><BarChart3 size={17}/></span><b>Creator Studio</b><small>Creator tools</small><ArrowRight size={14}/></Link>
        <div className="studio-tabs">
          {["Categories", "Lookbooks", "Saved Outfits"].map(item => <button key={item} className={tab === item ? "active" : ""} onClick={() => setTab(item)}>{item}</button>)}
        </div>
        {tab === "Categories" && <>
          <div className="studio-category-list">
            {["Tops", "Bottoms", "Dresses", "Outerwear", "Footwear", "Accessories"].map((item, index) => <button key={item} className={category === item ? "active" : ""} onClick={() => setCategory(item)}><span>{["♧", "▥", "♙", "▱", "⌁", "◷"][index]}</span>{item}<ArrowRight size={14}/></button>)}
          </div>
          <div className="studio-filter">
            <h4>Occasion</h4>
            <div className="choice-pills">{["Casual", "Party", "Office", "Ethnic"].map(item => <button key={item} className={occasion === item ? "active" : ""} onClick={() => setOccasion(item)}>{item}</button>)}</div>
          </div>
          <div className="studio-filter">
            <h4>Price Range</h4>
            <input type="range" min="499" max="4999" step="100" value={maxPrice} onChange={event => setMaxPrice(Number(event.target.value))}/>
            <div className="range-caption"><span>₹499</span><b>₹{maxPrice.toLocaleString("en-IN")}</b></div>
          </div>
          <div className="studio-product-list">
            <h4>Pieces to add <small>{filtered.length} styles</small></h4>
            {filtered.length ? filtered.map(product => <div className="studio-product" key={product.id}>
              <img src={product.image} alt={product.name}/>
              <div><b>{product.brand}</b><span>{product.name}</span><strong>{money(product.price)}</strong></div>
              <button onClick={() => addPiece(product)} aria-label={"Add " + product.name}><Plus size={16}/></button>
            </div>) : <p className="muted-note">No pieces in this price range. Try increasing your budget.</p>}
          </div>
        </>}
        {tab === "Lookbooks" && <div className="studio-presets">
          <p className="muted-note">Start with a ready-made look, then make it yours.</p>
          {sampleLooks.map(look => <button key={look.name} onClick={() => applyPreset(look)}><span className="preset-thumbs">{look.ids.slice(0, 3).map(id => <img key={id} src={products.find(p => p.id === id)?.image} alt=""/> )}</span><b>{look.name}</b><small>{look.tag} · Free preset</small><ArrowRight size={15}/></button>)}
        </div>}
        {tab === "Saved Outfits" && <div className="studio-presets">
          {drafts.length ? drafts.map(draft => <button key={draft.id} onClick={() => { setSelected(draft.productIds); setOccasion(draft.occasion); }}><span className="preset-thumbs">{draft.productIds.slice(0, 3).map(id => <img key={id} src={products.find(p => p.id === id)?.image} alt=""/> )}</span><b>{draft.name}</b><small>{money(draft.total)} · Saved draft</small><ArrowRight size={15}/></button>) : <div className="empty-inline"><Bookmark size={22}/><b>No saved drafts yet</b><span>Save an outfit to find it here.</span></div>}
        </div>}
      </aside>

      <section className="studio-canvas panel">
        <div className="canvas-topline"><span><Sparkles size={15}/> Outfit preview</span><div><button className={previewMode === "model" ? "selected" : ""} onClick={() => setPreviewMode("model")}>Model</button><button className={previewMode === "pieces" ? "selected" : ""} onClick={() => setPreviewMode("pieces")}>Pieces</button></div></div>
        {previewMode === "model" ? <div className="model-stage">
          <div className="stage-orbit"></div>
          <img src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=900&q=90" alt="Model preview for your outfit"/>
          <div className="stage-instruction"><b>Your look is taking shape</b><span>Add or swap pieces from the categories to build a combination.</span><ArrowDown size={20}/></div>
        </div> : <div className="piece-stage">{selectedProducts.map(product => <div key={product.id}><img src={product.image} alt={product.name}/><span>{product.name}</span></div>)}</div>}
        <div className="canvas-controls"><button onClick={() => setSelected([])} title="Clear outfit"><RotateCcw size={17}/></button><button onClick={() => setPreviewMode(previewMode === "model" ? "pieces" : "model")} title="Toggle preview"><Layers3 size={17}/></button></div>
        {published && <div className="published-note"><Check size={15}/> Outfit published to your AUDEGENCY community feed.</div>}
      </section>

      <aside className="studio-summary panel">
        <div className="studio-summary-actions"><button className="button light small" onClick={saveDraft} disabled={saving}><Bookmark size={15}/> {saving ? "Saving…" : "Save Draft"}</button><button className="button pink small" onClick={publishLook} disabled={saving}>{saving ? "Publishing…" : "Publish Look"} <ArrowRight size={14}/></button></div>
        <div className="summary-heading"><h3>Your Outfit</h3><span>{selectedProducts.length} pieces</span></div>
        <div className="selected-pieces">
          {selectedProducts.length ? selectedProducts.map(product => <div className="selected-piece" key={product.id}><img src={product.image} alt={product.name}/><button onClick={() => removePiece(product.id)} aria-label={"Remove " + product.name}><X size={12}/></button></div>) : <div className="empty-piece">Your canvas is empty. Choose a category and add a piece.</div>}
        </div>
        <div className="summary-total"><span>Total Price</span><b>{money(total)}</b></div>
        <div className="summary-actions"><span>Add to</span><div><button onClick={() => { selectedProducts.forEach(product => { if (!favorites.includes(product.id)) toggleFavorite(product.id); }); onNotify("Outfit pieces updated in your wishlist"); }}><Heart size={15}/> Wishlist</button><button onClick={() => { selectedProducts.forEach(addToBag); }}><ShoppingBag size={15}/> Bag</button></div></div>
        <div className="summary-share"><span>Share Your Look</span><div><button onClick={async () => { const link = window.location.origin + "/studio?look=" + encodeURIComponent(selected.join(",")); try { await navigator.clipboard.writeText(link); onNotify("Shareable outfit link copied"); } catch { onNotify("Share this outfit link: " + link); } }} aria-label="Copy shareable outfit link"><Link2 size={16}/></button><button onClick={() => onNotify("Social sharing will be connected with account integration")} aria-label="Instagram"><Share2 size={16}/></button><button onClick={saveDraft} aria-label="Save a copy"><Bookmark size={16}/></button></div></div>
        <div className="premium-mini"><Crown size={22}/><div><b>Go Premium</b><p>Unlock community-created outfits and more. Creators can earn a share when their looks are featured.</p><Link to="/profile">Explore benefits <ArrowRight size={13}/></Link></div></div>
        <p className="studio-disclaimer">Free preset looks are available to explore. Community-created looks require Premium access.</p>
      </aside>
    </section>

    <section className="section studio-community-section">
      <SectionHeading title="Trending in Community" subtitle="Get inspired by looks created by the AUDEGENCY community." action="Explore Community" onAction={() => window.location.assign("/community")}/>
      <div className="studio-trending">{products.slice(0, 4).map(product => <ProductCard key={product.id} product={product} favorite={favorites.includes(product.id)} onFavorite={toggleFavorite} onAdd={addToBag}/>)}</div>
    </section>
  </div>;
}


const creatorSeedLooks = [
  { id:"creator-look-1", name:"Street Casual Look", occasion:"Casual", views:48200, saves:8100, purchases:216, status:"Published", image:"https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=500&q=85", date:"Dec 18, 2026" },
  { id:"creator-look-2", name:"Minimal Summer Fit", occasion:"Casual", views:32700, saves:4600, purchases:89, status:"Published", image:"https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?auto=format&fit=crop&w=500&q=85", date:"Dec 12, 2026" },
  { id:"creator-look-3", name:"All Black Streetwear", occasion:"Streetwear", views:28700, saves:3900, purchases:76, status:"Published", image:"https://images.unsplash.com/photo-1529139574466-a303027c1d8b?auto=format&fit=crop&w=500&q=85", date:"Dec 08, 2026" },
  { id:"creator-look-4", name:"Festive Ethnic Look", occasion:"Ethnic", views:19400, saves:2800, purchases:46, status:"Draft", image:"https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=500&q=85", date:"Dec 02, 2026" }
];
const readCreatorLooks = () => {
  try {
    const saved = JSON.parse(localStorage.getItem("audegency-creator-looks") || "null");
    return Array.isArray(saved) ? saved : creatorSeedLooks;
  } catch { return creatorSeedLooks; }
};

export function CreatorStudio({ onNotify }) {
  const { user } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [creatorLoading, setCreatorLoading] = useState(false);
  const [looks, setLooks] = useState(() => user ? [] : readCreatorLooks());
  const [activeTab, setActiveTab] = useState("Published");
  const [period, setPeriod] = useState("Last 6 months");
  const [showPayout, setShowPayout] = useState(false);
  const [payoutAmount, setPayoutAmount] = useState("0");
  const [bankVerified, setBankVerified] = useState(false);
  const [selectedLook, setSelectedLook] = useState(null);
  const creatorName = dashboard?.creator?.handle || user?.username || "creator";
  const [creatorBio, setCreatorBio] = useState("Everyday looks, elevated. ✨");
  const [editingBio, setEditingBio] = useState(false);
  useEffect(() => {
    if (!user) return;
    let active = true;
    setCreatorLoading(true);
    Promise.all([api.get("/creators/dashboard"), api.get("/outfits")])
      .then(([data, outfits]) => {
        if (!active) return;
        setDashboard(data);
        const owned = (outfits || []).filter(item => item.creator_user_id === user.id).map(item => ({
          id: item.id, serverId: item.id, name: item.title, occasion: "Style",
          views: 0, saves: 0, purchases: 0, status: item.status === "published" ? "Published" : item.status === "archived" ? "Archived" : "Draft",
          image: item.cover_image_url || "https://images.unsplash.com/photo-1529139574466-a303027c1d8b?auto=format&fit=crop&w=500&q=85",
          date: item.created_at ? new Date(item.created_at).toLocaleDateString("en-IN") : "Recently"
        }));
        setLooks(owned);
      })
      .catch(error => {
        if (!active) return;
        if (error.status === 404) setDashboard({ needsApplication: true });
        else onNotify(error.message || "Creator dashboard could not be loaded.");
      })
      .finally(() => { if (active) setCreatorLoading(false); });
    return () => { active = false; };
  }, [user]);
  const visibleLooks = looks.filter(look => activeTab === "All" || look.status === activeTab);
  const totals = looks.reduce((acc, look) => ({ views:acc.views+(look.views||0), saves:acc.saves+(look.saves||0), purchases:acc.purchases+(look.purchases||0) }), {views:0,saves:0,purchases:0});
  const saveLooks = next => { setLooks(next); try { localStorage.setItem("audegency-creator-looks", JSON.stringify(next)); } catch {} };
  const changeStatus = (id,status) => {
    const look = looks.find(item => item.id === id);
    if (look?.serverId) {
      onNotify("Account-backed outfit status is managed through Style Studio in this demo.");
      return;
    }
    saveLooks(looks.map(look => look.id === id ? {...look,status} : look));
    onNotify("Preview look moved to " + status.toLowerCase());
  };
  const deleteLook = async id => {
    const look = looks.find(item => item.id === id);
    if (!look) return;
    if (look.serverId) {
      if (look.status !== "Draft") {
        onNotify("Only draft outfits can be deleted in this demo.");
        return;
      }
      try {
        await api.delete("/outfits/" + look.serverId);
      } catch (error) {
        onNotify(error.message || "Draft outfit could not be deleted.");
        return;
      }
    }
    saveLooks(looks.filter(look => look.id !== id));
    setSelectedLook(null);
    onNotify("Outfit removed from your creator workspace.");
  };
  const requestPayout = event => { event.preventDefault(); setShowPayout(false); onNotify("Payout request saved in this demo. Payment processing requires account verification."); };
  const chartValues = [0,0,0,0,0,0];
  return <div className="content new-page creator-page">
    <div className="creator-page-heading"><div><span className="eyebrow">✦ STYLE STUDIO / CREATOR TOOLS</span><h1>Creator <em>Studio</em></h1><p>Create, manage and grow your style content on AUDEGENCY.</p></div><div className="creator-heading-actions">{dashboard?.needsApplication && <button className="button light" onClick={async () => {
      if (!user) return onNotify("Sign in to apply as a creator.");
      const handle = window.prompt("Choose your creator handle (letters, numbers and underscores)");
      if (!handle?.trim()) return;
      try { const result = await api.post("/creators/apply", { handle: handle.trim(), bio: creatorBio }); setDashboard({ creator: result, available_balance: 0, ledger: [], note: "Application submitted for review." }); onNotify("Creator application submitted for review."); }
      catch (error) { onNotify(error.message || "Creator application could not be submitted."); }
    }}>Apply as Creator</button>}<Link className="button pink" to="/studio"><Plus size={16}/> Create New Outfit</Link></div></div>
    {creatorLoading && <p className="muted-note">Loading creator account…</p>}
    {dashboard?.creator && <p className="creator-demo-note">Creator account: @{dashboard.creator.handle} · {dashboard.creator.status}. {dashboard.note || ""}</p>}
    {!user && <p className="creator-demo-note">Sign in to view your creator dashboard. Demo figures below are not account earnings.</p>}
    <section className="creator-profile-card panel">
      <img src="https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=220&q=85" alt="Creator profile"/>
      <div className="creator-profile-copy"><h2>@{creatorName} <BadgeCheck size={17}/></h2><span>Fashion Creator · Since Mar 2025</span>{editingBio ? <form onSubmit={e=>{e.preventDefault();setEditingBio(false);onNotify("Preview bio updated on this device.");}}><input value={creatorBio} onChange={e=>setCreatorBio(e.target.value)}/><button className="button pink small">Save Preview</button></form> : <p>“{creatorBio}”</p>}</div>
      <div className="creator-profile-stat"><b>{looks.filter(x=>x.status==="Published").length}</b><span>Published Looks</span></div><div className="creator-profile-stat"><b>12.4K</b><span>Followers</span></div><div className="creator-profile-stat"><b>{totals.saves.toLocaleString("en-IN")}</b><span>Total Saves</span></div>
      <button className="button light small creator-edit-bio" onClick={()=>{if(user)return onNotify("Creator bio editing is preview-only; account profile editing is available from Profile.");setEditingBio(v=>!v);}}><Pencil size={13}/> Edit Bio</button>
    </section>
    <p className="creator-demo-note">Demo dashboard: sample views and purchases are illustrative. Earnings and payouts remain unavailable until verified, paid orders and return/refund adjustments are connected.</p>
    <section className="creator-metric-grid">
      <article className="creator-metric panel"><Wallet/><span>Demo Earnings</span><b>₹0</b><small className="positive">↗ 18% this month</small></article>
      <article className="creator-metric panel"><ShoppingBag/><span>Demo Purchases</span><b>{totals.purchases.toLocaleString("en-IN")}</b><small className="positive">↗ 21% this month</small></article>
      <article className="creator-metric panel"><Eye/><span>Total Views</span><b>{totals.views.toLocaleString("en-IN")}</b><small className="positive">↗ 36% this month</small></article>
      <article className="creator-metric panel"><Heart/><span>Total Saves</span><b>{totals.saves.toLocaleString("en-IN")}</b><small className="positive">↗ 28% this month</small></article>
      <article className="creator-metric creator-balance panel"><CircleDollarSign/><span>Available Balance</span><b>{money(Number(dashboard?.available_balance || 0))}</b><small>{dashboard?.ledger?.length || 0} ledger entries</small><button className="button pink small" onClick={()=>onNotify(dashboard?.note || "Payout processing is not configured yet.")}>Payout status</button></article>
    </section>
    <div className="creator-dashboard-grid">
      <section className="creator-looks-panel panel">
        <div className="creator-section-heading"><div><h2>My Content</h2><p>Manage your published looks, drafts and archived content.</p></div><Link to="/studio" className="button light small"><Plus size={14}/> New Look</Link></div>
        <div className="creator-content-tabs">{["Published","Draft","Archived","All"].map(tab=><button key={tab} onClick={()=>setActiveTab(tab)} className={activeTab===tab?"active":""}>{tab} <span>{tab==="Published"?looks.filter(x=>x.status==="Published").length:looks.filter(x=>x.status===tab).length}</span></button>)}</div>
        <div className="creator-look-grid">{visibleLooks.length ? visibleLooks.map(look=><article className="creator-look-card" key={look.id}><div className="creator-look-image"><img src={look.image} alt={look.name}/><span className={look.status==="Published"?"live":"draft"}>{look.status}</span><button aria-label="More options" onClick={()=>setSelectedLook(selectedLook===look.id?null:look.id)}><MoreHorizontal size={17}/></button>{selectedLook===look.id&&<div className="creator-look-menu">{!look.serverId&&look.status!=="Published"&&<button onClick={()=>changeStatus(look.id,"Published")}>Publish preview look</button>}{!look.serverId&&look.status!=="Archived"&&<button onClick={()=>changeStatus(look.id,"Archived")}>Archive preview</button>}{(!look.serverId||look.status==="Draft")&&<button onClick={()=>deleteLook(look.id)}>Delete{look.serverId?" draft":""}</button>}{look.serverId&&look.status!=="Draft"&&<small>Published account outfits are read-only here.</small>}</div>}</div><div className="creator-look-info"><b>{look.name}</b><small>{look.occasion} · {look.date}</small><div><span><Eye size={12}/> {(look.views||0).toLocaleString("en-IN")}</span><span><Heart size={12}/> {(look.saves||0).toLocaleString("en-IN")}</span><span><ShoppingBag size={12}/> {look.purchases||0}</span></div></div></article>) : <div className="creator-empty"><Layers3/><b>No {activeTab.toLowerCase()} looks yet</b><span>Create an outfit in Style Studio and save it here.</span><Link to="/studio">Open Style Studio <ArrowRight size={13}/></Link></div>}</div>
      </section>
      <aside className="creator-side-stack">
        <section className="creator-chart panel"><div className="creator-section-heading"><div><h2>Earnings Overview</h2><p>Creator revenue over time</p></div><select value={period} onChange={e=>setPeriod(e.target.value)} aria-label="Earnings chart period"><option>Last 6 months</option><option>Last 3 months</option><option>Last 30 days</option></select></div><div className="creator-chart-area"><div className="creator-chart-y"><span>₹0</span><span>₹0</span><span>₹0</span><span>₹0</span></div><div className="creator-bars">{chartValues.map((v,i)=><div key={i}><span style={{height:(v/30*100)+"%"}}/><small>{["Jul","Aug","Sep","Oct","Nov","Dec"][i]}</small></div>)}</div></div><div className="creator-chart-foot"><span><i/> Verified earnings after eligible order adjustments</span><b>₹0</b></div></section>
        <section className="creator-payout panel"><div className="creator-section-heading"><div><h2>Payout & Account</h2><p>Payment destination and schedule</p></div><CreditCard/></div><div className="creator-payout-row"><CreditCard/><span><b>{bankVerified?"Verified payout account":"No payout account connected"}</b><small>{bankVerified?"Verified account":"Connect and verify payout details in a secure account flow"}</small></span><BadgeCheck className={bankVerified?"verified":""}/></div><div className="creator-payout-row"><CalendarDays/><span><b>Payout schedule unavailable</b><small>Shown after secure payout setup and eligible earnings</small></span></div><button className="creator-text-button" onClick={()=>{setBankVerified(false);onNotify("Bank detail changes require secure account verification.");}}>Manage payout details <ArrowRight size={13}/></button></section>
      </aside>
    </div>
    <section className="creator-insights-grid">
      <article className="panel creator-insight"><TrendingUp/><div><h3>What’s performing</h3><p>Your Casual and Streetwear looks are getting the most saves. Try publishing more looks in these styles.</p></div></article>
      <article className="panel creator-insight"><Users/><div><h3>Grow your audience</h3><p>Complete your creator profile, post consistently and respond to community comments to build trust.</p></div></article>
      <article className="panel creator-insight"><ShieldCheck/><div><h3>Creator earnings policy</h3><p>Revenue share is calculated on eligible completed purchases, after cancellations, returns and refunds are reconciled.</p></div></article>
    </section>
    <section className="creator-attribution-note"><Package/><div><b>Creator attribution stays attached to every eligible outfit order.</b><p>Purchases retain the creator ID and outfit ID. Earnings shown here are a demo preview; final payouts depend on order completion and refund reconciliation.</p></div></section>
    {showPayout&&<div className="creator-modal-backdrop" role="presentation" onClick={()=>setShowPayout(false)}><form className="creator-payout-modal panel" role="dialog" aria-modal="true" aria-labelledby="creator-payout-title" onSubmit={requestPayout} onClick={e=>e.stopPropagation()}><button type="button" className="creator-modal-close" aria-label="Close payout dialog" onClick={()=>setShowPayout(false)}><X/></button><Wallet/><h2 id="creator-payout-title">Withdraw earnings</h2><p>Request a payout from your available creator balance.</p><label>Amount (INR)<input type="number" min="500" value={payoutAmount} onChange={e=>setPayoutAmount(e.target.value)} required/></label><div className="creator-modal-bank">No payout account connected <span>Secure verification required</span></div><button className="button pink" disabled={!bankVerified||Number(payoutAmount)<500}>Submit payout request</button><small>Demo only. No money is transferred. Payouts require verified payment details and eligible earnings after returns and refunds.</small></form></div>}
  </div>;
}

const communityPosts = [
  {id:"post-1",creator:"stylewithriya",time:"2h ago",title:"Minimal vibes for a perfect day ✨",tags:"#OOTD #Minimal #Casual",image:"https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=700&q=85",likes:"12.4k",comments:245,kind:"Outfits",occasion:"Casual"},
  {id:"post-2",creator:"fashionbyaryan",time:"4h ago",title:"Classic never goes out of style 🔥",tags:"#MensFashion #Classic",image:"https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=700&q=85",likes:"8.9k",comments:180,kind:"Style Tips",occasion:"Office"},
  {id:"post-3",creator:"divya.style",time:"5h ago",title:"Festive ready! 💕",tags:"#Ethnic #Festive",image:"https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=700&q=85",likes:"15.2k",comments:320,kind:"Outfits",occasion:"Ethnic"},
  {id:"post-4",creator:"aesthetic.rhea",time:"6h ago",title:"Summer in style ☀️",tags:"#Summer #Trendy",image:"https://images.unsplash.com/photo-1539109136881-3be0616acf4b?auto=format&fit=crop&w=700&q=85",likes:"7.1k",comments:120,kind:"Outfit Ideas",occasion:"Casual"},
  {id:"post-5",creator:"styleboxx",time:"1d ago",title:"My go-to look this season",tags:"#Lookbook #OutfitIdeas",image:"https://images.unsplash.com/photo-1591047139829-d91aecb6caea?auto=format&fit=crop&w=700&q=85",likes:"22.7k",comments:499,kind:"Lookbooks",occasion:"Casual"},
  {id:"post-6",creator:"krisha.fits",time:"1d ago",title:"Business casual, but make it chic",tags:"#OfficeWear #StyleTips",image:"https://images.unsplash.com/photo-1591369822096-ffd140ec948f?auto=format&fit=crop&w=700&q=85",likes:"11.3k",comments:276,kind:"Style Tips",occasion:"Office"}
];
const creators = [
  {name:"stylewithriya",followers:"245k",image:"https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=120&q=80"},
  {name:"fashionbyaryan",followers:"198k",image:"https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=120&q=80"},
  {name:"divya.style",followers:"176k",image:"https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=120&q=80"},
  {name:"aesthetic.rhea",followers:"143k",image:"https://images.unsplash.com/photo-1539109136881-3be0616acf4b?auto=format&fit=crop&w=120&q=80"}
];
const feedTabs = ["For You","Trending","Following","Outfit Ideas","Style Tips","Lookbooks","Challenges"];

export function Community({ onNotify }) {
  const { user } = useAuth();
  const [serverPosts, setServerPosts] = useState([]);
  const [feedLoading, setFeedLoading] = useState(false);
  const [activeTab, setActiveTab] = useState(window.location.pathname === "/lookbooks" || new URLSearchParams(window.location.search).get("tab") === "lookbooks" ? "Lookbooks" : "For You");
  const [category, setCategory] = useState("All Posts");
  const [occasion, setOccasion] = useState("All");
  const [likes, setLikes] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-community-likes") || "[]"); } catch { return []; } });
  const [saved, setSaved] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-community-saved") || "[]"); } catch { return []; } });
  const [following, setFollowing] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-community-following") || "[]"); } catch { return []; } });
  const [search, setSearch] = useState("");
  useEffect(() => { try { localStorage.setItem("audegency-community-likes", JSON.stringify(likes)); } catch {} }, [likes]);
  useEffect(() => { try { localStorage.setItem("audegency-community-saved", JSON.stringify(saved)); } catch {} }, [saved]);
  useEffect(() => { try { localStorage.setItem("audegency-community-following", JSON.stringify(following)); } catch {} }, [following]);
  const [communityLooks] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-community-outfits") || "[]").map(look => ({ id:look.id, creator:look.creator || "stylewitharjun", time:"Just now", title:look.title || look.name, tags:"#AUDEGENCY #Outfit", image:look.image, likes:"0", comments:0, kind:"Outfits", occasion:look.occasion || "Casual" })); } catch { return []; } });
  useEffect(() => {
    if (!user) {
      setServerPosts([]);
      setFeedLoading(false);
      try {
        setLikes(JSON.parse(localStorage.getItem("audegency-community-likes") || "[]"));
        setSaved(JSON.parse(localStorage.getItem("audegency-community-saved") || "[]"));
        setFollowing(JSON.parse(localStorage.getItem("audegency-community-following") || "[]"));
      } catch {
        setLikes([]);
        setSaved([]);
        setFollowing([]);
      }
      return;
    }
    let active = true;
    setFeedLoading(true);
    Promise.all([
      api.get("/community/posts?page=1"),
      api.get("/community/saved?page=1&page_size=100"),
      api.get("/community/liked?page=1&page_size=100"),
      api.get("/community/following")
    ]).then(([rows, savedRows, likedRows, followingRows]) => {
      if (!active) return;
      setServerPosts((rows || []).map(post => ({
        id: post.id,
        outfitId: post.outfit_id || null,
        creatorUserId: post.author_user_id || null,
        creator: "member-" + String(post.author_user_id || "").slice(0, 6),
        time: post.published_at ? new Date(post.published_at).toLocaleDateString("en-IN") : "Recently",
        title: post.caption || "Shared an AUDEGENCY look",
        tags: "#AUDEGENCY #Community",
        image: "https://images.unsplash.com/photo-1529139574466-a303027c1d8b?auto=format&fit=crop&w=700&q=85",
        likes: "—",
        comments: 0,
        kind: "Outfits",
        occasion: "Casual",
        serverBacked: true
      })));
      setSaved((savedRows || []).map(post => post.id));
      setLikes((likedRows || []).map(post => post.id));
      setFollowing((followingRows || []).map(profile => profile.user_id));
    })
      .catch(error => onNotify(error.message || "Community account data could not be loaded."))
      .finally(() => { if (active) setFeedLoading(false); });
    return () => { active = false; };
  }, [user]);
  const feedSource = serverPosts.length ? [...serverPosts, ...communityPosts] : [...communityLooks, ...communityPosts];
  const visiblePosts = feedSource.filter(post => (activeTab === "For You" || activeTab === "Trending" || activeTab === "Following" || post.kind === activeTab || (activeTab === "Challenges" && post.kind === "Outfit Ideas")) && (category === "All Posts" || post.kind === category) && (occasion === "All" || post.occasion === occasion) && (activeTab !== "Following" || following.includes(post.serverBacked ? post.creatorUserId : post.creator)) && (!search || (post.title + post.creator + post.tags).toLowerCase().includes(search.toLowerCase())));
  const toggle = (setter, id) => setter(old => old.includes(id) ? old.filter(x => x !== id) : [...old, id]);
  const toggleFollowPost = async post => {
    if (post.serverBacked && post.creatorUserId) {
      if (!user || post.creatorUserId === user.id) return;
      try {
        const result = await api.post("/community/users/" + post.creatorUserId + "/follow", {});
        setFollowing(current => result.following
          ? [...new Set([...current, post.creatorUserId])]
          : current.filter(id => id !== post.creatorUserId));
      } catch (error) { onNotify(error.message || "Follow status could not be updated."); }
      return;
    }
    toggle(setFollowing, post.creator);
  };

  return <div className="content new-page community-page">
    <section className="feature-hero community-hero">
      <div className="feature-hero-copy"><span className="eyebrow">✦ COMMUNITY</span><h1>Share. Discover. <em>Be Inspired.</em></h1><p>Explore stunning outfits, get style tips and showcase your own looks with the AUDEGENCY community.</p><Link className="button dark" to="/studio">Create Your Look <ArrowRight size={16}/></Link></div>
      <img src="https://images.unsplash.com/photo-1524504388940-b1c1722653e1?auto=format&fit=crop&w=1200&q=90" alt="Fashion community editorial"/>
      <span className="hero-script">Fashion<br/>Together.</span>
    </section>
    <div className="community-toolbar">
      <div className="community-tabs">{feedTabs.map(tab => <button key={tab} className={activeTab === tab ? "active" : ""} onClick={() => setActiveTab(tab)}>{tab}</button>)}</div>
      <button className="button pink small" onClick={async () => {
        if (!user) return onNotify("Sign in to publish a community post.");
        const caption = window.prompt("Write a caption for your post");
        if (!caption?.trim()) return;
        try {
          const created = await api.post("/community/posts", { caption: caption.trim() });
          setServerPosts(current => [{
            id: created.id, outfitId: created.outfit_id || null,
            creatorUserId: created.author_user_id || user.id,
            creator: "member-" + String(created.author_user_id || user.id || "").slice(0, 6),
            time: "Just now", title: created.caption || caption.trim(), tags: "#AUDEGENCY #Community",
            image: "https://images.unsplash.com/photo-1529139574466-a303027c1d8b?auto=format&fit=crop&w=700&q=85",
            likes: "—", comments: 0, kind: "Outfits", occasion: "Casual", serverBacked: true
          }, ...current]);
          onNotify("Your post was published.");
        } catch (error) { onNotify(error.message || "Post could not be published."); }
      }}>＋ Create Post</button>
    </div>
    <div className="community-layout">
      <aside className="community-left panel">
        <h3>Explore Community</h3><h4>Categories</h4>
        {["All Posts","Outfits","Lookbooks","Style Tips","Fashion Hacks","Challenges"].map(item => <button key={item} className={category === item ? "active" : ""} onClick={() => setCategory(item)}>{item}</button>)}
        <div className="side-divider"/><h4>Occasion</h4>
        {["All","Casual","Party","Office","Ethnic","Travel"].map(item => <label key={item}><input type="radio" name="community-occasion" checked={occasion === item} onChange={() => setOccasion(item)}/>{item === "All" ? "Any occasion" : item}</label>)}
        <div className="side-divider"/><h4>Popular Tags</h4><div className="tag-cloud">{["#OOTD","#FashionTips","#StyleInspo","#MixAndMatch","#Trendy","#AudegencyLooks"].map(tag => <button key={tag} onClick={() => setSearch(tag.replace("#",""))}>{tag}</button>)}</div>
        <div className="premium-side"><Crown/><b>Go Premium</b><p>Unlock exclusive content, join challenges and earn rewards.</p><Link to="/profile">Explore Premium <ArrowRight size={12}/></Link></div>
      </aside>
      <main className="community-feed">
        <div className="community-feature">
          <div><span className="trending-label">✦ TRENDING IN COMMUNITY</span><h2>Monsoon<br/>Style Inspo</h2><p>Stay stylish, even in the rain!</p><button className="button light small" onClick={() => setActiveTab("Trending")}>Explore Looks <ArrowRight size={14}/></button></div>
          <img src="https://images.unsplash.com/photo-1591369822096-ffd140ec948f?auto=format&fit=crop&w=900&q=85" alt="Monsoon inspired outfit"/>
          <span className="feature-dots">● ○ ○ ○</span>
        </div>
        <div className="community-feed-title"><div><h2>{activeTab === "For You" ? "Made for your feed" : activeTab}</h2><p>Discover new creators and outfit inspiration.</p></div><input value={search} onChange={event => setSearch(event.target.value)} placeholder="Search community posts"/></div>
        <div className="community-post-grid">
          {feedLoading && <p className="muted-note">Loading your community feed…</p>}
          {visiblePosts.map(post => <article className="community-post panel" key={post.id}>
            <div className="post-author"><img src={creators.find(person => person.name === post.creator)?.image || post.image} alt=""/><div><b>{post.creator}</b><small>{post.time}</small></div><button disabled={post.serverBacked && post.creatorUserId === user?.id} onClick={() => toggleFollowPost(post)}>{following.includes(post.serverBacked ? post.creatorUserId : post.creator) ? "Following" : "Follow"}</button></div>
            {post.outfitId ? <Link className="post-photo" to={"/outfit/" + post.outfitId}><img src={post.image} alt={post.title}/><span>♡ {post.likes}</span></Link> : <div className="post-photo"><img src={post.image} alt={post.title}/><span>♡ {post.likes}</span></div>}
            <div className="post-body">{post.outfitId ? <Link className="post-title-link" to={"/outfit/" + post.outfitId}><b>{post.title}</b></Link> : <b>{post.title}</b>}<p>{post.tags}</p><div className="post-actions"><button onClick={async () => {
                if (post.serverBacked) {
                  if (!user) return onNotify("Sign in to like community posts.");
                  try { const result = await api.post("/community/posts/" + post.id + "/like", {}); setLikes(current => result.liked ? [...new Set([...current, post.id])] : current.filter(id => id !== post.id)); }
                  catch (error) { onNotify(error.message || "Like could not be saved."); }
                } else toggle(setLikes, post.id);
              }} className={likes.includes(post.id) ? "liked" : ""}><Heart size={16} fill={likes.includes(post.id) ? "currentColor" : "none"}/> {likes.includes(post.id) ? "Liked" : "Like"}</button><button onClick={async () => {
                if (!post.serverBacked) return onNotify("Comments are available on account-backed posts.");
                if (!user) return onNotify("Sign in to comment.");
                const body = window.prompt("Write a comment");
                if (!body?.trim()) return;
                try {
                  await api.post("/community/posts/" + post.id + "/comments", { body: body.trim() });
                  const comments = await api.get("/community/posts/" + post.id + "/comments?page=1&page_size=100");
                  setServerPosts(current => current.map(item => item.id === post.id ? { ...item, comments: comments.length } : item));
                  onNotify("Comment added.");
                } catch (error) { onNotify(error.message || "Comment could not be added."); }
              }}>◯ {post.comments}</button><button onClick={() => onNotify("Share link will be available after publishing") }><Share2 size={15}/></button><button className={saved.includes(post.id) ? "liked" : ""} onClick={async () => {
                if (!post.serverBacked) return toggle(setSaved, post.id);
                if (!user) return onNotify("Sign in to save community posts.");
                try {
                  const result = await api.post("/community/posts/" + post.id + "/save", {});
                  setSaved(current => result.saved ? [...new Set([...current, post.id])] : current.filter(id => id !== post.id));
                } catch (error) { onNotify(error.message || "Post could not be saved."); }
              }}><Bookmark size={15}/></button></div></div>
          </article>)}
          {!visiblePosts.length && <div className="empty-inline"><b>No posts found</b><span>Try another community tab or search term.</span></div>}
        </div>
      </main>
      <aside className="community-right">
        <section className="panel side-panel"><div className="side-panel-heading"><h3>Trending Creators</h3><button onClick={() => onNotify("Creator discovery will be connected to community data")}>See All →</button></div>{creators.map(person => <div className="creator-row" key={person.name}><img src={person.image} alt=""/><div><b>{person.name}</b><small>{person.followers} followers</small></div><button onClick={() => toggle(setFollowing, person.name)}>{following.includes(person.name) ? "Following" : "Follow"}</button></div>)}</section>
        <section className="panel side-panel challenge-panel"><h3>Community Challenges</h3><div className="challenge-art"><span>🏆</span><b>#MixItYourWay</b><small>Create 3 outfits using just 2 tops!</small><button onClick={() => onNotify("Challenge participation will be linked to your profile")}>Join Challenge <ArrowRight size={13}/></button></div></section>
        <section className="panel side-panel"><div className="side-panel-heading"><h3>Top Lookbooks</h3><Link to="/community?tab=lookbooks">See All →</Link></div><div className="top-lookbooks">{lookbooks.slice(0,3).map(look => <button key={look.title} onClick={() => navigate("/explore?tab=lookbook")}><img src={look.image} alt=""/><span>{look.title}</span></button>)}</div></section>
      </aside>
    </div>
    <section className="section community-more"><SectionHeading title="Explore More from Community" subtitle="Discover curated content, lookbooks and more."/><div className="community-more-grid">{[["Community Lookbooks","Explore →","https://images.unsplash.com/photo-1591047139829-d91aecb6caea?auto=format&fit=crop&w=700&q=80"],["Style Tips & Hacks","Learn More →","https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?auto=format&fit=crop&w=700&q=80"],["Outfit Challenges","Join Now →","https://images.unsplash.com/photo-1539109136881-3be0616acf4b?auto=format&fit=crop&w=700&q=80"],["Featured Creators","Follow Them →","https://images.unsplash.com/photo-1524504388940-b1c1722653e1?auto=format&fit=crop&w=700&q=80"]].map(item => <button key={item[0]} onClick={() => setActiveTab(item[0].includes("Lookbook") ? "Lookbooks" : item[0].includes("Challenge") ? "Challenges" : "Trending")}><img src={item[2]} alt=""/><span><b>{item[0]}</b><small>{item[1]}</small></span></button>)}</div></section>
  </div>;
}

export function AIStylist({ onNotify, favorites = [], toggleFavorite, addToBag }) {
  const [prompt, setPrompt] = useState("");
  const [occasion, setOccasion] = useState("Casual");
  const [generated, setGenerated] = useState(false);
  const [loading, setLoading] = useState(false);
  const [recommendations, setRecommendations] = useState([]);
  const [source, setSource] = useState("preview");
  const generateIdeas = async () => {
    if (loading) return;
    setLoading(true);
    setGenerated(false);
    try {
      const result = await api.post("/ai/stylist", {
        prompt: prompt.trim(),
        occasion,
        budget_max: null,
        preferred_colors: []
      }, { auth: false });
      const mapped = (result.products || []).map(item => ({
        id: item.slug, apiId: item.id, slug: item.slug, brand: item.brand || "AUDEGENCY",
        name: item.name, category: "All", occasion: item.occasion_tags || [occasion],
        department: "Unisex", price: Number(item.price || 0), mrp: Number(item.price || 0),
        rating: 0, reviews: "Catalog match",
        badge: null, image: item.image_url || "",
        sizes: [...new Set((item.variants || []).map(variant => variant.size).filter(Boolean))],
        variants: item.variants || []
      })).filter(item => item.image);
      setRecommendations(mapped);
      setSource("backend");
      setGenerated(true);
      onNotify(result.explanation || (mapped.length ? "Styling suggestions are ready." : "No catalog matches found."));
    } catch (error) {
      const fallback = products.filter(product => product.occasion.includes(occasion) &&
        (!prompt.trim() || (product.name + " " + product.brand + " " + product.category).toLowerCase().includes(prompt.trim().toLowerCase().split(/\\s+/)[0]))).slice(0, 4);
      setRecommendations(fallback);
      setSource("preview");
      setGenerated(true);
      onNotify("Live catalog unavailable; showing clearly labelled preview suggestions.");
    } finally { setLoading(false); }
  };
  return <div className="content new-page ai-page">
    <section className="feature-hero ai-hero">
      <div className="feature-hero-copy"><span className="eyebrow">✦ AUDEGENCY STYLE</span><h1>Your personal <em>Stylist.</em></h1><p>Describe the vibe, occasion or outfit you have in mind. Get styling inspiration tailored to your brief.</p></div>
      <img src="https://images.unsplash.com/photo-1529139574466-a303027c1d8b?auto=format&fit=crop&w=1200&q=85" alt="Fashion styling inspiration"/>
    </section>
    <section className="ai-workspace panel">
      <div className="ai-intro"><Sparkles size={24}/><div><h2>What would you like to wear?</h2><p>Describe your occasion and style. Suggestions are ranked from active AUDEGENCY catalog products. Generative AI can be added in a later phase.</p></div></div>
      <label className="ai-field-label" htmlFor="ai-style-prompt">Describe your style</label>
      <textarea id="ai-style-prompt" value={prompt} onChange={event => setPrompt(event.target.value)} placeholder="e.g. A relaxed but polished outfit for a weekend brunch..." rows={4}/>
      <div className="ai-occasion"><b>Occasion</b><div>{["Casual","Office","Party","Ethnic","Travel"].map(item => <button key={item} className={occasion === item ? "active" : ""} onClick={() => {setOccasion(item);setGenerated(false);}}>{item}</button>)}</div></div>
      <button className="button dark" disabled={loading} onClick={generateIdeas}><WandSparkles size={16}/> {loading ? "Finding matches…" : "Find outfit ideas"}</button>
    </section>
    {generated && <section className="section ai-results"><SectionHeading title={occasion + " inspiration"} subtitle={(prompt.trim() || "A few pieces to start building your look.") + (source === "ai" ? " · AI stylist recommendations" : source === "backend" ? " · Live catalog matches" : " · Preview catalog")}/>{recommendations.length ? <div className="products">{recommendations.map(product => <ProductCard key={product.id} product={product} favorite={favorites.includes(product.id)} onFavorite={toggleFavorite} onAdd={addToBag}/>)}</div> : <div className="empty-inline"><b>No matching products found</b><span>Try a different occasion or a broader description.</span></div>}</section>}
  </div>;
}

const profileLooks = [
  {title:"Summer Vibes",tag:"Casual · Breezy",image:"https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=500&q=85"},
  {title:"Office Chic",tag:"Formal · Classy",image:"https://images.unsplash.com/photo-1591369822096-ffd140ec948f?auto=format&fit=crop&w=500&q=85"},
  {title:"Festive Ready",tag:"Ethnic · Elegant",image:"https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=500&q=85"},
  {title:"Street Style",tag:"Trendy · Cool",image:"https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=500&q=85"}
];

export function Profile({ favorites = [], onNotify }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [serverOrders, setServerOrders] = useState([]);
  const [serverOutfits, setServerOutfits] = useState([]);
  const [profileLoading, setProfileLoading] = useState(false);
  const [activeTab, setActiveTab] = useState("Overview");
  const [displayName, setDisplayName] = useState("stylewithriya");
  const [editing, setEditing] = useState(false);
  const [draftName, setDraftName] = useState(displayName);
  const [studioDrafts] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-studio-drafts") || "[]"); } catch { return []; } });
  const [publishedLooks] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-published-look-previews") || "[]"); } catch { return []; } });
  const [orders, setOrders] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-orders") || "[]"); } catch { return []; } });
  useEffect(() => {
    if (!user) return;
    let active = true;
    setProfileLoading(true);
    Promise.all([api.get("/profile"), api.get("/orders"), api.get("/outfits")]).then(([profile, rows, outfits]) => {
      if (!active) return;
      setDisplayName(profile.display_name || profile.username || user.username || user.email || "AUDEGENCY member");
      setDraftName(profile.display_name || profile.username || user.username || "");
      setServerOrders(rows || []);
      setServerOutfits((outfits || []).filter(item => item.creator_user_id === user.id).map(item => ({
        id: item.id, name: item.title, cover: item.cover_image_url,
        status: item.status, createdAt: item.created_at
      })));
      setOrders([]);
    }).catch(error => onNotify(error.message || "Account profile could not be loaded."))
      .finally(() => { if (active) setProfileLoading(false); });
    return () => { active = false; };
  }, [user]);
  const tabs = ["Overview","My Outfits","Saved","Wishlist","Lookbooks","Orders","Achievements"];
  const accountLinks = ["Profile","My Orders","Wishlist","Saved Outfits","Lookbooks","Settings","Help & Support","Logout"];
  const wishlistProducts = products.filter(product => favorites.includes(product.id));
  return <div className="content new-page profile-page">
    <section className="profile-hero">
      <img className="profile-avatar-large" src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=260&q=85" alt="Profile avatar"/>
      <div className="profile-intro"><h1>{displayName} <span>✓</span></h1><p>Fashion enthusiast <i/> Your AUDEGENCY style story</p><p>Creating looks, exploring styles and sharing fashion inspiration. ✨</p><div className="profile-actions"><button className="button dark small" onClick={() => { setEditing(!editing); setDraftName(displayName); }}>{editing ? "Cancel edit" : "Edit Profile"}</button><button className="button light small" onClick={() => onNotify("Profile share link will be available after account setup")}><Share2 size={15}/> Share</button></div>{editing && <form className="profile-edit" onSubmit={async event => { event.preventDefault(); const nextName = draftName.trim() || displayName; try { if (user) await api.patch("/profile", { display_name: nextName }); setDisplayName(nextName); setEditing(false); onNotify(user ? "Profile updated." : "Demo profile updated on this device."); } catch (error) { onNotify(error.message || "Profile could not be updated."); } }}><input value={draftName} onChange={event => setDraftName(event.target.value)} aria-label="Display name"/><button className="button pink small">Save</button></form>}</div>
      <div className="profile-stats"><div><b>{user ? serverOutfits.length : 12}</b><span>Outfits Created</span></div><div><b>—</b><span>Following</span></div><div><b>—</b><span>Likes</span></div></div><span className="profile-script">Fashion<br/>Beyond Limits</span>
    </section>
    {profileLoading && <p className="muted-note">Loading your account details…</p>}
    <div className="profile-tabs">{tabs.map(tab => <button key={tab} onClick={() => setActiveTab(tab)} className={activeTab === tab ? "active" : ""}>{tab}</button>)}</div>
    <div className="profile-layout">
      <aside className="profile-sidebar panel">
        <h3>My Account</h3>
        {accountLinks.map((item, i) => <button key={item} className={item === "Profile" ? "active" : ""} onClick={() => {
          if (item === "My Orders") setActiveTab("Orders");
          else if (item === "Wishlist") setActiveTab("Wishlist");
          else if (item === "Saved Outfits") setActiveTab("Saved");
          else if (item === "Lookbooks") setActiveTab("Lookbooks");
          else if (item === "Logout") logout().then(() => navigate("/")).catch(error => onNotify(error.message || "Could not sign out."));
          else onNotify(item + " settings will be available with account services");
        }}>{["♙","▣","♡","▤","▧","⚙","?","↪"][i]} {item}</button>)}
        <div className="premium-side"><Crown/><b>Go Premium</b><p>Unlock exclusive content and creator rewards.</p><Link to="/community">Explore benefits <ArrowRight size={12}/></Link></div>
      </aside>
      <main className="profile-main">
        {activeTab === "Overview" && <>
          <div className="profile-overview-grid">
            <section className="panel overview-stats"><div className="profile-section-heading"><div><h2>Your Style Overview</h2><p>A quick look at your fashion journey</p></div><button onClick={() => setEditing(true)}>Edit Profile</button></div><p className="muted-note">Illustrative demo metrics — complete account analytics are not connected yet.</p><div className="stat-cards">{[[ "♧","12","Outfits Created"],["▤","87","Saved Items"],["♥","3.2K","Total Likes"],["🏆","2","Challenges Won"]].map(row => <div key={row[2]}><span>{row[0]}</span><b>{row[1]}</b><small>{row[2]}</small></div>)}</div></section>
            <section className="panel preference-panel"><h3>Style Preference</h3><div className="preference-content"><div className="donut-chart"></div><div className="preference-legend"><span>● Casual <b>34%</b></span><span>● Ethnic <b>28%</b></span><span>● Trendy <b>24%</b></span><span>● Formal <b>14%</b></span></div></div></section>
          </div>
          <section className="panel profile-looks-section"><SectionHeading title="My Outfits" subtitle="Your curated style collections" action="View All" onAction={() => setActiveTab("My Outfits")}/><div className="profile-look-grid">{profileLooks.map(look => <button className="profile-look" key={look.title} onClick={() => onNotify(look.title + " outfit details will open from your saved collection")}><img src={look.image} alt=""/><b>{look.title}</b><small>{look.tag}</small></button>)}</div></section>
          <div className="profile-lower-grid"><section className="panel saved-collection"><SectionHeading title="Saved Collections" action="View All" onAction={() => setActiveTab("Saved")}/><div>{profileLooks.slice(0,3).map(look => <img key={look.title} src={look.image} alt={look.title}/>)}</div></section><section className="panel wishlist-collection"><SectionHeading title="Wishlist" subtitle="Items you love, but haven't bought yet" action="View All" onAction={() => setActiveTab("Wishlist")}/><div>{(wishlistProducts.length ? wishlistProducts : products.slice(0,3)).slice(0,4).map(product => <img key={product.id} src={product.image} alt={product.name}/>)}</div></section></div>
          <div className="profile-lower-grid"><section className="panel activity-panel"><h3>Recent Activity</h3>{["You saved a new outfit","You liked a community look","You explored a new lookbook"].map((item,i)=><div key={item}><span>{["♥","♡","✦"][i]}</span><p>{item}<small>{["2h ago","1d ago","2d ago"][i]}</small></p></div>)}</section><section className="panel achievement-panel"><h3>Your Achievements</h3><p>Keep going, you're doing great!</p><div><span>★<small>Style Creator</small></span><span>✦<small>Community Star</small></span><span>♛<small>Trendsetter</small></span></div></section></div>
        </>}
        {activeTab === "My Outfits" && <section className="panel profile-tab-panel"><SectionHeading title="My Outfits" subtitle={user ? "Outfits saved to your account" : "Your outfit previews saved from Style Studio"}/>{user ? (serverOutfits.length ? <div className="profile-look-grid">{serverOutfits.map(look => <article className="profile-look" key={look.id}><img src={look.cover || profileLooks[0].image} alt=""/><b>{look.name}</b><small>{look.status} · {look.createdAt ? new Date(look.createdAt).toLocaleDateString("en-IN") : "Saved"}</small></article>)}</div> : <div className="empty-inline"><Layers3/><b>No account outfits yet</b><span>Create and save a look in Style Studio.</span></div>) : (publishedLooks.length ? <div className="profile-look-grid">{publishedLooks.map(look => <button className="profile-look" key={look.id} onClick={() => onNotify("Open this outfit in Style Studio using its shared preview link")}><img src={products.find(product => product.id === look.productIds[0])?.image || profileLooks[0].image} alt=""/><b>{look.name}</b><small>{money(look.total)} · Local preview</small></button>)}</div> : <div className="empty-inline"><Layers3/><b>No outfit previews yet</b><span>Create a look in Style Studio to see it here.</span></div>)}<Link className="button dark small" to="/studio">Create a New Look <ArrowRight size={14}/></Link></section>}
        {activeTab === "Saved" && <section className="panel profile-tab-panel"><SectionHeading title="Saved Collections" subtitle="Your saved outfit drafts"/>{studioDrafts.length ? <div className="profile-look-grid">{studioDrafts.map(draft => <button className="profile-look" key={draft.id} onClick={() => onNotify("Draft saved on this device — open Style Studio to continue editing")}><img src={products.find(product => product.id === draft.productIds[0])?.image || profileLooks[0].image} alt=""/><b>{draft.name}</b><small>{money(draft.total)} · Saved draft</small></button>)}</div> : <div className="empty-inline"><Bookmark/><b>No saved outfit drafts yet</b><span>Save an outfit in Style Studio to see it here.</span></div>}</section>}
        {activeTab === "Wishlist" && <section className="panel profile-tab-panel"><SectionHeading title="Your Wishlist" subtitle={wishlistProducts.length + " saved products"}/>{wishlistProducts.length ? <div className="profile-wishlist-grid">{wishlistProducts.map(product => <article key={product.id}><img src={product.image} alt={product.name}/><b>{product.brand}</b><span>{product.name}</span></article>)}</div> : <div className="empty-inline"><Heart/><b>Your wishlist is waiting</b><span>Save products from Explore to see them here.</span><Link to="/explore">Explore styles <ArrowRight size={13}/></Link></div>}</section>}
        {activeTab === "Lookbooks" && <section className="panel profile-tab-panel"><SectionHeading title="Lookbooks" subtitle="Curated outfit inspiration"/><div className="profile-look-grid">{lookbooks.map(look => <button className="profile-look" key={look.title}><img src={look.image} alt=""/><b>{look.title}</b><small>{look.subtitle}</small></button>)}</div></section>}
        {activeTab === "Orders" && <section className="panel profile-tab-panel"><SectionHeading title="My Orders" subtitle={user ? "Orders linked to your account" : "Orders created in this browser demo"}/>{(user ? serverOrders : orders).length ? <div className="profile-orders-list">{(user ? serverOrders : orders).map(order=><article key={order.id || order.order_number}><div className="profile-order-heading"><b>{order.order_number || order.id}</b><span>{new Date(order.placed_at || order.createdAt || Date.now()).toLocaleDateString("en-IN")}</span><strong>{money(Number(order.grand_total ?? order.total ?? 0))}</strong></div><small>{order.status}{order.payment_status ? " · "+order.payment_status : order.paymentMethod ? " · "+order.paymentMethod : ""}</small>{order.items?.length > 0 && <div className="profile-order-items">{order.items.map((item,index)=><div key={(item.id || item.productId || index)+"-"+index}><span>{item.product_name || item.productName || "Order item"} × {item.quantity}</span></div>)}</div>}</article>)}</div> : <div className="empty-inline"><Package/><b>No orders yet</b><span>{user ? "Your account orders will appear here after checkout." : "Your demo orders will appear here after checkout."}</span><Link to="/explore">Explore products <ArrowRight size={13}/></Link></div>}</section>}
        {activeTab === "Achievements" && <section className="panel profile-tab-panel"><SectionHeading title="Your Achievements" subtitle="Milestones from your style journey"/><div className="achievement-large">{["Style Creator","Community Star","Trendsetter","Challenge Champion"].map((item,i)=><div key={item}><span>{["★","✦","♛","🏆"][i]}</span><b>{item}</b><small>{["Create 5 outfits","Get 1K likes","Be in top 10","Complete 3 challenges"][i]}</small></div>)}</div></section>}
      </main>
    </div>
  </div>;
}

export function SmartFit({ onNotify }) {
  const { user } = useAuth();
  const [serverProfileId, setServerProfileId] = useState(null);
  const [step,setStep]=useState(1), [shoppingFor,setShoppingFor]=useState("Men"), [height,setHeight]=useState(""), [unit,setUnit]=useState("cm");
  const [measurements,setMeasurements]=useState({chest:"",waist:"",hip:"",shoulder:""});
  const [category,setCategory]=useState("Tops"), [occasion,setOccasion]=useState("Casual"), [usualSize,setUsualSize]=useState("M"), [fit,setFit]=useState("Regular");
  const [saved,setSaved]=useState(()=>{try{return JSON.parse(localStorage.getItem("audegency-fit-profile")||"null")}catch{return null}});
  const recommendations=products.filter(p=>(p.category===category||(category==="Tops"&&p.category==="Ethnic"))&&p.occasion.includes(occasion)).slice(0,3);
  const updateMeasurement=(key,value)=>setMeasurements(v=>({...v,[key]:value}));
  useEffect(() => {
    setServerProfileId(null);
    if (!user) return;
    let active = true;
    api.get("/fit/profiles").then(rows => {
      if (!active || !rows?.length) return;
      const latest = rows[0];
      setServerProfileId(latest.id);
      setUsualSize(latest.usual_size || "Not sure");
      setFit(latest.fit_preference || "Regular");
      setHeight(latest.height_cm ? String(latest.height_cm) : "");
      const stored = latest.measurements || {};
      setMeasurements({ chest: stored.chest || "", waist: stored.waist || "", hip: stored.hip || "", shoulder: stored.shoulder || "" });
      setSaved({ ...latest, shoppingFor: stored.shoppingFor || "Men", unit: "cm", category: stored.category || "Tops", occasion: stored.occasion || "Casual" });
    }).catch(error => onNotify(error.message || "Saved fit profile could not be loaded."));
    return () => { active = false; };
  }, [user]);
  const saveProfile=async()=>{
    const profile={shoppingFor,height,unit,measurements,category,occasion,usualSize,fit,updatedAt:new Date().toISOString()};
    try {
      localStorage.setItem("audegency-fit-profile",JSON.stringify(profile));
      setSaved(profile);
      if (user) {
        const heightCm = height ? Number(unit === "in" ? Number(height) * 2.54 : height) : null;
        const storedMeasurements = { ...measurements, shoppingFor, category, occasion, unit };
        const payload = { label: "My fit preferences", height_cm: heightCm, usual_size: usualSize === "Not sure" ? null : usualSize, fit_preference: fit, measurements: storedMeasurements };
        const savedProfile = serverProfileId
          ? await api.patch("/fit/profiles/" + serverProfileId, payload)
          : await api.post("/fit/profiles", payload);
        setServerProfileId(savedProfile.id);
        const result = await api.post("/fit/profiles/" + savedProfile.id + "/recommendations", {});
        onNotify("Fit preferences saved. " + (result.items?.length || 0) + " basic size matches found.");
      } else onNotify("Fit preferences saved on this device. Sign in to sync them.");
    } catch(error) { onNotify(error.message || "Could not save your fit profile."); }
  };
  const loadProfile=()=>{if(!saved)return;setShoppingFor(saved.shoppingFor||"Men");setHeight(saved.height||"");setUnit(saved.unit||"cm");setMeasurements(saved.measurements||{chest:"",waist:"",hip:"",shoulder:""});setCategory(saved.category||"Tops");setOccasion(saved.occasion||"Casual");setUsualSize(saved.usualSize||"M");setFit(saved.fit||"Regular");setStep(1);onNotify("Saved fit profile loaded")};
  const steps=["Basic Details","Measurements","Fit Preference","Recommendation"];
  return <div className="content new-page smartfit-page">
    <section className="feature-hero smartfit-hero smartfit-hero-complete"><div className="feature-hero-copy"><span className="eyebrow">✦ AI-POWERED FIT GUIDANCE</span><h1>Smart Size &amp; <em>Fit Advisor</em></h1><h2>Get a more comfortable fit, with less guesswork.</h2><p>Share optional measurements and fit preferences to explore size suggestions across AUDEGENCY categories.</p><button className="button dark" onClick={()=>document.getElementById("fit-journey")?.scrollIntoView({behavior:"smooth"})}>Start My Fit Journey <ArrowRight size={15}/></button></div><img src="https://images.unsplash.com/photo-1551488831-00ddcb6c6bd3?auto=format&fit=crop&w=1200&q=90" alt="Clothing details and fashion styling"/><span className="smartfit-hero-note">Your comfort.<br/>Your choice.</span></section>
    <section className="smartfit-benefits"><div><span>◎</span><b>Preference-led guidance</b><small>Start with what feels comfortable</small></div><div><span>♧</span><b>Category-aware suggestions</b><small>Different size charts, different fits</small></div><div><span>⌁</span><b>Save your fit profile</b><small>Update it whenever you need</small></div></section>
    <section className="smartfit-intro"><div><span className="eyebrow">YOUR FIT JOURNEY</span><h2>A helpful starting point for <em>finding your fit.</em></h2><p>Complete the steps below. Measurements are optional, and you can change your preferences at any time.</p></div><div className="fit-perks"><span>✓ No body scoring</span><span>✓ Optional measurements</span><span>✓ You stay in control</span></div></section>
    <section className="smartfit-journey" id="fit-journey">
      <aside className="fit-journey-sidebar panel"><h3>Your Fit Journey</h3><div className="fit-step-list">{steps.map((label,i)=><button type="button" key={label} className={step===i+1?"active":step>i+1?"complete":""} onClick={()=>{if(i+1<step||i+1===4&&step===4)setStep(i+1)}}><span>{step>i+1?<Check size={15}/>:i+1}</span><div><b>{label}</b><small>{["A few basics to get started","Optional clothing measurements","Choose how you like clothes to fit","Your suggested starting size"][i]}</small></div></button>)}</div>{saved&&<div className="saved-fit-card"><b>Fit profile saved</b><small>Use your saved preferences next time.</small><button type="button" onClick={loadProfile}>Load saved profile <ArrowRight size={13}/></button></div>}</aside>
      <form className="fit-journey-form panel" onSubmit={e=>{e.preventDefault();setStep(s=>Math.min(4,s+1))}}>
        <div className="fit-progress-head"><span>Step {step} of 4</span><b>{Math.round(step/4*100)}% complete</b></div><div className="fit-progress-track"><span style={{width:(step/4*100)+"%"}}/></div>
        {step===1&&<div className="fit-step-content"><span className="eyebrow">LET'S GET STARTED</span><h2>Basic Details</h2><p>Choose the department you are shopping in. Height is optional and is only used as additional context.</p><label className="fit-field-label">I'm shopping for</label><div className="fit-choice-grid">{["Men","Women","Kids","Unisex"].map(x=><button type="button" key={x} className={shoppingFor===x?"chosen":""} onClick={()=>setShoppingFor(x)}>{x}</button>)}</div><div className="fit-form-row"><label className="fit-field-label">Height (optional)<div className="fit-input-unit"><input type="number" min="50" max="230" value={height} onChange={e=>setHeight(e.target.value)} placeholder="e.g. 170"/><select value={unit} onChange={e=>setUnit(e.target.value)}><option value="cm">cm</option><option value="in">in</option></select></div></label><label className="fit-field-label">Shopping category<select value={category} onChange={e=>setCategory(e.target.value)}>{["Tops","Bottoms","Dresses","Ethnic","Footwear","Accessories"].map(x=><option key={x}>{x}</option>)}</select></label></div><div className="fit-privacy-note"><Check size={16}/><span>Only share details you are comfortable providing. You can continue without entering a height.</span></div></div>}
        {step===2&&<div className="fit-step-content"><span className="eyebrow">OPTIONAL SIZE DETAILS</span><h2>Body Measurements</h2><p>If you want, add clothing measurements using a tape measure. Leave any field blank if you prefer.</p><div className="fit-measure-grid">{[["chest","Chest"],["waist","Waist"],["hip","Hip"],["shoulder","Shoulder"]].map(([key,label])=><label className="fit-field-label" key={key}>{label}<div className="fit-input-unit"><input type="number" min="20" max="250" step="0.5" value={measurements[key]} onChange={e=>updateMeasurement(key,e.target.value)} placeholder="Optional"/><span>{unit}</span></div></label>)}</div><div className="fit-guide-card"><span>ⓘ</span><div><b>Need help measuring?</b><p>Use the garment or brand size guide as your reference. Measurements are optional fit context in this demo.</p></div></div><button type="button" className="fit-text-button" onClick={()=>setMeasurements({chest:"",waist:"",hip:"",shoulder:""})}>Clear measurements</button></div>}
        {step===3&&<div className="fit-step-content"><span className="eyebrow">MAKE IT FEEL RIGHT</span><h2>Fit Preferences</h2><p>There is no one right fit. Choose the style you prefer for the clothes you are browsing.</p><label className="fit-field-label">Your usual size</label><div className="fit-size-options">{["XS","S","M","L","XL","XXL","Not sure"].map(x=><button type="button" key={x} className={usualSize===x?"chosen":""} onClick={()=>setUsualSize(x)}>{x}</button>)}</div><label className="fit-field-label">How do you prefer your clothes to fit?</label><div className="fit-preference-grid">{[["Slim","Closer to the garment's shape"],["Regular","A familiar everyday fit"],["Relaxed","A little extra room"],["Oversized","A loose, roomy style"]].map(([name,desc])=><button type="button" key={name} className={fit===name?"chosen":""} onClick={()=>setFit(name)}><b>{name}</b><small>{desc}</small></button>)}</div><div className="fit-form-row"><label className="fit-field-label">Occasion<select value={occasion} onChange={e=>setOccasion(e.target.value)}>{["Casual","Office","Party","Ethnic","Travel","Festive"].map(x=><option key={x}>{x}</option>)}</select></label><label className="fit-field-label">Product category<select value={category} onChange={e=>setCategory(e.target.value)}>{["Tops","Bottoms","Dresses","Ethnic","Footwear","Accessories"].map(x=><option key={x}>{x}</option>)}</select></label></div></div>}
        {step===4&&<div className="fit-step-content"><span className="eyebrow">YOUR FIT SNAPSHOT</span><h2>Your starting recommendation</h2><p>Based on the preferences you selected. Always check the brand's own size chart before ordering.</p><div className="fit-result-highlight"><span>Suggested starting size</span><strong>{usualSize==="Not sure"?"Check size chart":usualSize}</strong><small>{fit} fit · {category} · {occasion}</small></div><div className="fit-result-details"><div><b>Shopping for</b><span>{shoppingFor}</span></div><div><b>Measurements added</b><span>{Object.values(measurements).filter(Boolean).length} of 4</span></div><div><b>Height</b><span>{height?height+" "+unit:"Not provided"}</span></div></div><div className="fit-confidence-note"><Sparkles size={17}/><p><b>About this suggestion</b><br/>This is a preference-based starting point using sample catalog data, not a guaranteed size prediction. Brand sizing and garment measurements can vary.</p></div><button type="button" className="fit-text-button" onClick={()=>setStep(3)}>Edit my preferences</button></div>}
        <div className="fit-step-actions">{step>1&&<button type="button" className="button light" onClick={()=>setStep(step-1)}>Back</button>}{step<3&&<button type="submit" className="button pink">Next: {steps[step]} <ArrowRight size={15}/></button>}{step===3&&<button type="submit" className="button pink">See My Recommendation <ArrowRight size={15}/></button>}{step===4&&<><button type="button" className="button light" onClick={()=>setStep(1)}>Start Again</button><button type="button" className="button pink" onClick={saveProfile}>Save Fit Profile <Bookmark size={15}/></button></>}</div>
      </form>
      <aside className="fit-why-panel"><div className="panel fit-why-card"><h3>Why use Smart Fit?</h3><div><span>♧</span><p><b>Preference-led</b><small>Your comfort choices come first.</small></p></div><div><span>⌁</span><p><b>Category-aware</b><small>Suggestions consider what you are shopping for.</small></p></div><div><span>✓</span><p><b>Flexible</b><small>Update or skip details whenever you like.</small></p></div></div><div className="fit-guide-promo"><span>✦</span><div><b>Every brand fits differently</b><p>Check the product's Size &amp; Fit section for garment-specific measurements.</p></div></div></aside>
    </section>
    <section className="fit-category-strip"><div><span className="eyebrow">ONE PROFILE, MANY CATEGORIES</span><h2>Explore fit guidance across the store</h2><p>Switch categories to get relevant product and size-chart context.</p></div><div>{["Tops","Bottoms","Dresses","Ethnic","Footwear","Accessories"].map(x=><button type="button" key={x} className={category===x?"active":""} onClick={()=>{setCategory(x);setStep(3)}}>{x}<ArrowRight size={13}/></button>)}</div></section>
    <section className="fit-product-section"><div className="section-heading"><div><span className="eyebrow">MATCHED TO YOUR SELECTION</span><h2>Explore {category} styles</h2><p>Sample catalog picks for your selected occasion: {occasion}.</p></div></div><div className="fit-product-grid">{(recommendations.length?recommendations:products.slice(0,3)).map(p=><article className="fit-product-card" key={p.id}><img src={p.image} alt={p.name}/><div><b>{p.brand}</b><span>{p.name}</span><strong>{new Intl.NumberFormat("en-IN",{style:"currency",currency:"INR",maximumFractionDigits:0}).format(p.price)}</strong><small>View product size guide before purchase</small></div></article>)}</div></section>
    <p className="fit-page-disclaimer">Smart Fit is a shopping aid, not a medical or body assessment tool. Measurements are optional. Recommendations are illustrative until connected to verified brand size charts and a production recommendation service.</p>
  </div>;
}

