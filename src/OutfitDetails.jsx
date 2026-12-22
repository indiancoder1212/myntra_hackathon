import { useEffect, useMemo, useState } from "react";
import { Link, useParams, useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Bookmark, Check, Heart, MessageCircle, Pencil, Share2, ShoppingBag, Sparkles, Star } from "lucide-react";
import { products } from "./data";
import { api } from "./api";
import "./outfit-details.css";

const money = value => new Intl.NumberFormat("en-IN", { style:"currency", currency:"INR", maximumFractionDigits:0 }).format(value);
const outfitCatalog = {
  "post-1": { title:"Minimal Vibes for a Perfect Day", creator:"stylewithriya", followers:"245k", image:"https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=1100&q=90", description:"An effortless everyday combination with clean lines and comfortable layers.", occasion:"Casual, College, Weekend", style:"Minimal, Everyday", season:"All Season", fit:"Relaxed", ids:["mango-blazer","levis-denim","puma-sneakers","caprese-bag"], likes:"12.4k", comments:245 },
  "post-2": { title:"Classic Never Goes Out of Style", creator:"fashionbyaryan", followers:"198k", image:"https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=1100&q=90", description:"A sharp, versatile look built around timeless menswear staples.", occasion:"Office, Dinner, Casual", style:"Classic, Smart Casual", season:"All Season", fit:"Regular", ids:["hm-black-shirt","levis-denim","bata-loafers","voyage-sunglasses"], likes:"8.9k", comments:180 },
  "post-3": { title:"Festive Ready", creator:"divya.style", followers:"176k", image:"https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=1100&q=90", description:"A festive outfit with rich details and an elegant traditional feel.", occasion:"Festive, Celebration", style:"Ethnic, Elegant", season:"Festive Season", fit:"Regular", ids:["libas-kurta","bata-loafers","caprese-bag"], likes:"15.2k", comments:320 },
  "post-4": { title:"Summer in Style", creator:"aesthetic.rhea", followers:"143k", image:"https://images.unsplash.com/photo-1539109136881-3be0616acf4b?auto=format&fit=crop&w=1100&q=90", description:"Light, easy pieces for sunny days and relaxed plans.", occasion:"Casual, Travel", style:"Fresh, Relaxed", season:"Spring / Summer", fit:"Easy Fit", ids:["dressberry-dress","puma-sneakers","voyage-sunglasses"], likes:"7.1k", comments:120 },
  "post-5": { title:"My Go-To Look This Season", creator:"styleboxx", followers:"92k", image:"https://images.unsplash.com/photo-1591047139829-d91aecb6caea?auto=format&fit=crop&w=1100&q=90", description:"A practical seasonal edit with pieces that work together.", occasion:"Casual, Weekend", style:"Layered, Streetwear", season:"All Season", fit:"Relaxed", ids:["roadster-hoodie","levis-denim","puma-sneakers"], likes:"22.7k", comments:499 },
  "post-6": { title:"Business Casual, But Make It Chic", creator:"krisha.fits", followers:"121k", image:"https://images.unsplash.com/photo-1591369822096-ffd140ec948f?auto=format&fit=crop&w=1100&q=90", description:"Polished workwear with a modern, comfortable silhouette.", occasion:"Office, Meetings", style:"Business Casual", season:"All Season", fit:"Regular", ids:["mango-blazer","only-trousers","bata-loafers","caprese-bag"], likes:"11.3k", comments:276 },
  "lookbook-casual-edit": { title:"Casual Edit", creator:"AUDEGENCY", followers:"Community", image:"https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?auto=format&fit=crop&w=1100&q=90", description:"Curated everyday outfits designed to make getting dressed easier.", occasion:"Casual, Travel", style:"Everyday, Effortless", season:"All Season", fit:"Comfortable", ids:["roadster-hoodie","levis-denim","puma-sneakers"], likes:"4.8k", comments:64 }
};

export function OutfitDetails({ onNotify, addToBag }) {
  const { outfitId } = useParams();
  const navigate = useNavigate();
  const publishedLook = (() => {
    try { return JSON.parse(localStorage.getItem("audegency-community-outfits") || "[]").find(look => String(look.id) === String(outfitId)); }
    catch { return null; }
  })();
  const [serverData, setServerData] = useState(null);
  const [serverProducts, setServerProducts] = useState([]);
  useEffect(() => {
    let active = true;
    setServerData(null);
    setServerProducts([]);
    if (outfitCatalog[outfitId] || publishedLook) return () => { active = false; };
    Promise.all([
      api.get("/outfits/" + outfitId),
      api.get("/catalog/products?page=1&page_size=100", { auth: false })
    ]).then(([detail, catalog]) => {
      if (!active) return;
      const productMap = new Map((catalog.items || []).map(product => [product.id, product]));
      const mappedProducts = (detail.items || []).map(item => {
        const source = productMap.get(item.product_id);
        if (!source) return null;
        const variants = source.variants || [];
        const price = variants.length ? Math.min(...variants.map(variant => Number(variant.price))) : 0;
        const primary = (source.images || []).find(image => image.is_primary) || source.images?.[0];
        return {
          id: source.slug, apiId: source.id, slug: source.slug, name: source.name,
          brand: source.brand || "AUDEGENCY", category: "All", occasion: source.occasion_tags || [],
          department: source.gender_target || "Unisex", price, mrp: price, rating: 0,
          reviews: "Catalog item", badge: null, image: primary?.image_url || "",
          sizes: [...new Set(variants.map(variant => variant.size).filter(Boolean))], variants
        };
      }).filter(Boolean);
      setServerProducts(mappedProducts);
      const outfit = detail.outfit;
      setServerData({
        title: outfit.title, creator: "AUDEGENCY member", followers: "Community",
        image: outfit.cover_image_url || mappedProducts[0]?.image || outfitCatalog["post-1"].image,
        description: outfit.description || "A community-created outfit published with AUDEGENCY.",
        occasion: "Community", style: "Creator styling", season: "All Season",
        fit: "Creator selected", ids: mappedProducts.map(product => product.id),
        likes: "—", comments: 0
      });
    }).catch(error => {
      if (active) console.warn("Could not load account-backed outfit.", error);
    });
    return () => { active = false; };
  }, [outfitId]);
  const data = outfitCatalog[outfitId] || (publishedLook ? {
    title: publishedLook.title || publishedLook.name || "Community Outfit",
    creator: publishedLook.creator || "stylewitharjun",
    followers: "Creator",
    image: publishedLook.image || products.find(product => product.id === publishedLook.productIds?.[0])?.image || outfitCatalog["post-1"].image,
    description: "A community-created outfit published with AUDEGENCY Style Studio.",
    occasion: publishedLook.occasion || "Everyday",
    style: "Community style",
    season: "All Season",
    fit: "Creator selected",
    ids: publishedLook.productIds || [],
    likes: "0",
    comments: 0
  } : serverData);
  const items = useMemo(() => serverProducts.length ? serverProducts : (data?.ids || []).map(id => products.find(product => product.id === id)).filter(Boolean), [data, serverProducts]);
  const [selected, setSelected] = useState(() => data?.ids || []);
  useEffect(() => { setSelected(data?.ids || []); }, [outfitId, serverData]);
  const [liked, setLiked] = useState(false);
  const [saved, setSaved] = useState(false);
  const [following, setFollowing] = useState(false);
  const [comment, setComment] = useState("");
  const [comments, setComments] = useState([
    { name:"ritika_style", text:"This is such a clean look! Perfect for everyday. ✨", likes:316 },
    { name:"fashion_boy09", text:"Love how all the pieces work together.", likes:209 }
  ]);
  const chosenItems = items.filter(item => selected.includes(item.id));
  const total = chosenItems.reduce((sum, item) => sum + item.price, 0);
  const original = chosenItems.reduce((sum, item) => sum + item.mrp, 0);
  const toggleItem = id => setSelected(current => current.includes(id) ? current.filter(item => item !== id) : [...current, id]);
  const editLook = () => navigate("/studio?look=" + encodeURIComponent(selected.join(",")));
  const addEntireOutfit = async () => {
    if (!chosenItems.length) return onNotify("Select at least one available item first.");
    const results = await Promise.all(chosenItems.map(item => addToBag(item, { creatorId: data.creator, outfitId, outfitTitle: data.title, size: item.sizes?.find(size => size === "M") || item.sizes?.[0] || "", color: "As shown", quantity: 1 })));
    const added = results.filter(Boolean).length;
    if (added === chosenItems.length) onNotify("All selected outfit items were added to your bag.");
    else onNotify(added ? `${added} of ${chosenItems.length} outfit items were added. Check unavailable variants.` : "No outfit items could be added. Check available sizes and variants.");
  };
  const share = async () => {
    const url = window.location.href;
    try { await navigator.clipboard.writeText(url); onNotify("Outfit link copied."); }
    catch { onNotify("Share this outfit URL: " + url); }
  };
  if (!data) return <div className="content empty"><h2>Outfit not found</h2><p>This look may have been removed or is not available on this device.</p><Link className="button dark" to="/community">Back to Community</Link></div>;

  const submitComment = event => {
    event.preventDefault();
    if (!comment.trim()) return;
    setComments(current => [{ name:"you", text:comment.trim(), likes:0 }, ...current]);
    setComment("");
    onNotify("Comment added to this local preview.");
  };

  return <div className="content outfit-detail-page">
    <div className="outfit-breadcrumb"><Link to="/community">Community</Link><span>›</span><span>Outfits</span><span>›</span><b>{data.title}</b></div>
    <button className="outfit-back-mobile" onClick={() => navigate(-1)}><ArrowLeft size={18}/> Back</button>
    <section className="outfit-detail-grid">
      <div className="outfit-gallery">
        <div className="outfit-thumbnails">{[data.image, ...items.slice(0,4).map(item => item.image)].map((src,index)=><button className={index===0?"active":""} key={src+index} onClick={event => { const hero=document.getElementById("outfit-hero-image"); if(hero) hero.src=src; }}><img src={src} alt={"Outfit view "+(index+1)}/></button>)}</div>
        <div className="outfit-main-image"><img id="outfit-hero-image" src={data.image} alt={data.title}/><button className={"outfit-image-heart "+(liked?"active":"")} onClick={()=>setLiked(!liked)} aria-label="Like outfit"><Heart fill={liked?"currentColor":"none"}/></button><span className="outfit-image-count">1 / {items.length+1}</span></div>
      </div>
      <div className="outfit-main-info">
        <span className="outfit-kind"><Sparkles size={14}/> Community Look</span>
        <h1>{data.title}</h1>
        <p className="outfit-description">{data.description}</p>
        <div className="outfit-creator">
          <img src={data.image} alt="Creator avatar"/>
          <div><b>@{data.creator}</b><small>{data.creator==="AUDEGENCY"?"Curated collection": "Fashion Enthusiast · "+data.followers+" Followers"}</small></div>
          {data.creator!=="AUDEGENCY" && <button className={following?"following":""} onClick={()=>setFollowing(!following)}>{following?"Following":"Follow"}</button>}
        </div>
        <div className="outfit-social-actions">
          <button className={liked?"active":""} onClick={()=>setLiked(!liked)}><Heart size={19} fill={liked?"currentColor":"none"}/>{liked?"Liked":data.likes+" Likes"}</button>
          <button onClick={()=>document.getElementById("outfit-comments")?.scrollIntoView({behavior:"smooth"})}><MessageCircle size={19}/>{comments.length+data.comments} Comments</button>
          <button onClick={share}><Share2 size={18}/>Share</button>
          <button className={saved?"active":""} onClick={()=>{setSaved(!saved);onNotify(saved?"Removed from saved outfits":"Saved to your outfits (local preview)");}}><Bookmark size={18}/>{saved?"Saved":"Save"}</button>
        </div>
        <div className="outfit-items-heading"><div><h2>Outfit Items ({chosenItems.length})</h2><span>Choose which pieces to purchase</span></div><div className="outfit-total"><small>Total Outfit Price</small><b>{money(total)}</b>{original>total&&<span>{money(original)} · {Math.round((1-total/original)*100)}% off</span>}</div></div>
        <div className="outfit-item-list">{items.map(item=><article className={"outfit-item "+(!selected.includes(item.id)?"muted":"")} key={item.id}>
          <img src={item.image} alt={item.name}/>
          <div className="outfit-item-copy"><b>{item.brand}</b><span>{item.name}</span><small>Color: As shown · Size: Select on product page</small></div>
          <div className="outfit-item-price"><b>{money(item.price)}</b><del>{money(item.mrp)}</del></div>
          <button className={"outfit-item-check "+(selected.includes(item.id)?"checked":"")} onClick={()=>toggleItem(item.id)} aria-label={"Toggle "+item.name}>{selected.includes(item.id)?<Check size={15}/>: "+"}</button>
        </article>)}</div>
        <div className="outfit-primary-actions"><button className="button light" onClick={editLook}><Pencil size={17}/> Edit Outfit</button><button className="button pink" onClick={addEntireOutfit}><ShoppingBag size={17}/> Add Entire Outfit to Cart</button></div>
        <p className="outfit-attribution-note">Creator attribution: <b>{data.creator}</b> · Outfit reference: <b>{outfitId}</b>. Final creator earnings require verified order, payment, return and refund records.</p>
      </div>
      <aside className="outfit-side-column">
        <section className="outfit-about-card"><h3>About this Outfit</h3>{[["♡","Occasion",data.occasion],["◇","Style",data.style],["✧","Season",data.season],["▣","Fit",data.fit]].map(row=><div className="outfit-about-row" key={row[1]}><span>{row[0]}</span><div><b>{row[1]}</b><small>{row[2]}</small></div></div>)}</section>
        <section className="outfit-recreate-card"><Layers3Icon/><h3>Recreate This Look</h3><p>Want a similar look with your own pieces?</p><button onClick={editLook}>Open Outfit Builder <ArrowRight size={15}/></button><div className="recreate-mini-items">{items.slice(0,2).map(item=><img key={item.id} src={item.image} alt={item.name}/>)}</div></section>
      </aside>
    </section>
    <section className="outfit-lower-grid">
      <div className="outfit-more-panel"><div className="outfit-section-heading"><div><h2>More from @{data.creator}</h2><p>Discover more looks from this creator.</p></div><button onClick={()=>navigate("/community")}>View Community <ArrowRight size={14}/></button></div><div className="outfit-more-cards">{items.slice(0,3).map(item=><Link to={"/product/"+item.id} key={item.id}><img src={item.image} alt={item.name}/><b>{item.name}</b><span>{money(item.price)}</span></Link>)}</div></div>
      <div className="outfit-comments-panel" id="outfit-comments"><div className="outfit-section-heading"><div><h2>Comments ({comments.length+data.comments})</h2><p>Join the conversation.</p></div></div><form className="outfit-comment-form" onSubmit={submitComment}><input value={comment} onChange={event=>setComment(event.target.value)} placeholder="Add a comment..." aria-label="Add a comment"/><button aria-label="Post comment"><ArrowRight size={18}/></button></form>{comments.map((item,index)=><article className="outfit-comment" key={item.name+index}><div className="comment-avatar">{item.name.slice(0,1).toUpperCase()}</div><div><b>@{item.name}</b><p>{item.text}</p><small>♡ {item.likes}　 Reply</small></div></article>)}</div>
    </section>
  </div>;
}

function Layers3Icon(){return <span className="recreate-layers" aria-hidden="true">▱</span>}
