import { useEffect, useRef, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Header, BottomNav, Footer } from "./components";
import { Home, Explore, CategoryPage, ProductDetails } from "./pages";
import { AIStylist, Community, CreatorStudio, Profile, SmartFit, StyleStudio } from "./newPages";
import { Cart } from "./Cart";
import { Checkout } from "./Checkout";
import { OutfitDetails } from "./OutfitDetails";
import { AuthPage } from "./AuthPage";
import { useAuth } from "./AuthContext";
import { api } from "./api";
import { products, replaceCatalogProducts } from "./data";

function normalizeCart(payload) {
  return (payload?.items || []).map(item => {
    const product = products.find(entry => entry.apiId === item.product_id);
    if (!product) return null;
    return {
      lineId: item.id,
      serverItemId: item.id,
      productId: product.id,
      size: item.size || "",
      color: item.color || "As shown",
      quantity: item.quantity,
      selected: true,
      creatorId: null,
      outfitId: null,
      outfitTitle: null
    };
  }).filter(Boolean);
}

export default function App() {
  const { user } = useAuth();
  const [query, setQuery] = useState("");
  const [favorites, setFavorites] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-favorites") || "[]"); } catch { return []; } });
  const [cart, setCart] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-cart") || "[]"); } catch { return []; } });
  const [catalogVersion, setCatalogVersion] = useState(0);
  const bagCount = cart.reduce((sum, line) => sum + (Number(line.quantity) || 0), 0);
  const [toast, setToast] = useState("");
  const previousUserId = useRef(user?.id ?? null);
  const skipGuestPersistence = useRef(false);

  useEffect(() => {
    const nextUserId = user?.id ?? null;
    if (previousUserId.current && previousUserId.current !== nextUserId) {
      setCart([]);
      setFavorites([]);
      if (!nextUserId) skipGuestPersistence.current = true;
    }
    previousUserId.current = nextUserId;
  }, [user?.id]);

  useEffect(() => {
    let active = true;
    Promise.all([api.get("/catalog/categories", { auth: false }), api.get("/catalog/products?page=1&page_size=100", { auth: false })])
      .then(([categories, page]) => {
        if (!active || !page?.items?.length) return;
        const categoryNames = new Map((categories || []).map(category => [category.id, category.name]));
        const mapped = page.items.map(item => {
          const variants = item.variants || [];
          const price = variants.length ? Math.min(...variants.map(variant => Number(variant.price))) : 0;
          const primary = (item.images || []).find(image => image.is_primary) || item.images?.[0];
          const fallback = products.find(product => product.id === item.slug);
          return {
            id: item.slug,
            apiId: item.id,
            slug: item.slug,
            brand: item.brand || "AUDEGENCY",
            name: item.name,
            category: categoryNames.get(item.category_id) || "All",
            occasion: item.occasion_tags || [],
            department: item.gender_target || "Unisex",
            price,
            mrp: price,
            rating: fallback?.rating || 0,
            reviews: fallback?.reviews || "New",
            badge: null,
            image: primary?.image_url || fallback?.image || "",
            images: (item.images || []).map(image => image.image_url).filter(Boolean),
            sizes: [...new Set(variants.map(variant => variant.size).filter(Boolean))],
            variants
          };
        }).filter(product => product.image);
        if (mapped.length) {
          replaceCatalogProducts(mapped);
          setCatalogVersion(value => value + 1);
        }
      })
      .catch(error => console.warn("Catalog API unavailable; showing preview catalog.", error));
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!toast) return;
    const id = window.setTimeout(() => setToast(""), 2600);
    return () => window.clearTimeout(id);
  }, [toast]);

  useEffect(() => {
    if (!user) return;
    let active = true;
    Promise.all([api.get("/cart"), api.get("/wishlist")]).then(([serverCart, wishlist]) => {
      if (!active) return;
      setCart(normalizeCart(serverCart));
      const ids = (wishlist?.items || []).map(item => products.find(product => product.apiId === item.id)?.id).filter(Boolean);
      setFavorites(ids);
    }).catch(error => console.warn("Could not sync account shopping data.", error));
    return () => { active = false; };
  }, [user, catalogVersion]);

  useEffect(() => {
    if (user) return;
    if (skipGuestPersistence.current) {
      skipGuestPersistence.current = false;
      return;
    }
    try {
      localStorage.setItem("audegency-cart", JSON.stringify(cart));
      localStorage.setItem("audegency-favorites", JSON.stringify(favorites));
    } catch (error) {
      console.error("Could not persist guest shopping data", error);
    }
  }, [cart, favorites, user]);

  const notify = message => setToast(message);
  const toggleFavorite = async id => {
    const adding = !favorites.includes(id);
    const product = products.find(item => item.id === id);
    setFavorites(old => adding ? [...old, id] : old.filter(value => value !== id));
    if (user && product?.apiId) {
      try {
        if (adding) await api.post("/wishlist/items/" + product.apiId, {});
        else await api.delete("/wishlist/items/" + product.apiId);
      } catch (error) {
        setFavorites(old => adding
          ? old.filter(value => value !== id)
          : old.includes(id) ? old : [...old, id]);
        notify(error.message || "Wishlist could not be updated.");
      }
    }
  };

  const addToBag = async (product, options = {}) => {
    if (!product?.id) return false;
    const quantity = Math.max(1, Math.min(10, Number(options.quantity) || 1));
    if (user && (!product.apiId || !product.variants?.length)) {
      notify("This is a preview-only product and cannot be added to your account cart yet.");
      return false;
    }
    if (user && product.variants?.length) {
      const matchingVariants = product.variants.filter(item =>
        (!options.size || item.size === options.size) &&
        (!options.color || options.color === "As shown" || item.color === options.color)
      );
      const variant = matchingVariants[0];
      if (!variant) {
        notify("That size and colour combination is not available. Please choose an available option.");
        return false;
      }
      try {
        await api.post("/cart/items", { variant_id: variant.id, quantity });
        const serverCart = await api.get("/cart");
        setCart(normalizeCart(serverCart));
        notify(product.name + " added to your bag");
        return true;
      } catch (error) {
        notify(error.message || "Could not add this item to your bag.");
        return false;
      }
    }
    const lineOptions = {
      productId: product.id,
      size: options.size || product.sizes?.find(size => size === "M") || product.sizes?.[0] || "",
      color: options.color || "As shown",
      creatorId: options.creatorId || null,
      outfitId: options.outfitId || null,
      outfitTitle: options.outfitTitle || null
    };
    setCart(current => {
      const match = current.find(line => line.productId === lineOptions.productId &&
        line.size === lineOptions.size && line.color === lineOptions.color &&
        line.creatorId === lineOptions.creatorId && line.outfitId === lineOptions.outfitId);
      if (match) return current.map(line => line.lineId === match.lineId
        ? { ...line, quantity: Math.min(10, (Number(line.quantity) || 1) + quantity), selected: true }
        : line);
      return [...current, { ...lineOptions, lineId: (globalThis.crypto?.randomUUID?.() || "line-" + Date.now() + "-" + Math.random().toString(36).slice(2)), quantity, selected: true, addedAt: new Date().toISOString() }];
    });
    notify(product.name + " added to your preview bag");
    return true;
  };

  const updateServerCartItem = async (line, quantity) => {
    if (!line?.serverItemId) return true;
    try {
      await api.patch("/cart/items/" + line.serverItemId, { quantity });
      return true;
    } catch (error) {
      notify(error.message || "Could not update the item quantity.");
      return false;
    }
  };

  const removeServerCartItem = async line => {
    if (!line?.serverItemId) return true;
    try {
      await api.delete("/cart/items/" + line.serverItemId);
      return true;
    } catch (error) {
      notify(error.message || "Could not remove the item from your account cart.");
      return false;
    }
  };

  return <div className="app-shell" data-catalog-version={catalogVersion}>
    <a className="skip-link" href="#main-content">Skip to content</a>
    <Header query={query} setQuery={setQuery} bagCount={bagCount}/>
    <main id="main-content"><Routes>
      <Route path="/" element={<Home favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag}/>}/>
      <Route path="/login" element={<AuthPage/>}/>
      <Route path="/explore" element={<Explore query={query} setQuery={setQuery} favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag}/>}/>
      <Route path="/category/:category" element={<CategoryPage favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag}/>}/>
      <Route path="/product/:productId" element={<ProductDetails favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag} onNotify={notify}/>}/>
      <Route path="/cart" element={<Cart cart={cart} setCart={setCart} favorites={favorites} toggleFavorite={toggleFavorite} onNotify={notify} onRemoveItem={removeServerCartItem} onUpdateItem={updateServerCartItem}/>}/>
      <Route path="/checkout" element={<Checkout cart={cart} setCart={setCart} onNotify={notify} onRemoveItem={removeServerCartItem}/>}/>
      <Route path="/outfit/:outfitId" element={<OutfitDetails onNotify={notify} addToBag={addToBag}/>}/>
      <Route path="/studio" element={<StyleStudio favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag} onNotify={notify}/>}/>
      <Route path="/creator-studio" element={<CreatorStudio onNotify={notify}/>}/>
      <Route path="/smart-fit" element={<SmartFit onNotify={notify}/>}/>
      <Route path="/ai" element={<AIStylist favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag} onNotify={notify}/>}/>
      <Route path="/community" element={<Community onNotify={notify}/>}/>
      <Route path="/profile" element={<Profile favorites={favorites} onNotify={notify}/>}/>
      <Route path="/lookbooks" element={<Community onNotify={notify}/>}/>
      <Route path="*" element={<Navigate to="/" replace/>}/>
    </Routes></main>
    <Footer/><BottomNav/>
    {toast && <div className="toast" role="status">{toast}</div>}
  </div>;
}
