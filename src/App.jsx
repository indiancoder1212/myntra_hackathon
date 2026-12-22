import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Header, BottomNav, Footer } from "./components";
import { Home, Explore, CategoryPage, ProductDetails } from "./pages";
import { AIStylist, Community, CreatorStudio, Profile, SmartFit, StyleStudio } from "./newPages";
import { Cart } from "./Cart";
import { Checkout } from "./Checkout";
import { OutfitDetails } from "./OutfitDetails";

export default function App() {
  const [query, setQuery] = useState("");
  const [favorites, setFavorites] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-favorites") || "[]"); } catch { return []; } });
  const [cart, setCart] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-cart") || "[]"); } catch { return []; } });
  const bagCount = cart.reduce((sum, line) => sum + (Number(line.quantity) || 0), 0);
  const [toast, setToast] = useState("");
  useEffect(() => {
    if (!toast) return;
    const id = window.setTimeout(() => setToast(""), 2600);
    return () => window.clearTimeout(id);
  }, [toast]);
  useEffect(() => { try { localStorage.setItem("audegency-cart", JSON.stringify(cart)); } catch (error) { console.error("Could not persist cart", error); } }, [cart]);
  useEffect(() => { try { localStorage.setItem("audegency-favorites", JSON.stringify(favorites)); } catch (error) { console.error("Could not persist wishlist", error); } }, [favorites]);
  const notify = message => setToast(message);
  const toggleFavorite = id => setFavorites(old => old.includes(id) ? old.filter(x => x !== id) : [...old, id]);
  const addToBag = (product, options = {}) => {
    if (!product?.id) return;
    const quantity = Math.max(1, Math.min(10, Number(options.quantity) || 1));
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
    notify(product.name + " added to your bag");
  };
  return <div className="app-shell">
    <Header query={query} setQuery={setQuery} bagCount={bagCount}/>
    <main><Routes>
      <Route path="/" element={<Home favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag}/>}/>
      <Route path="/explore" element={<Explore query={query} setQuery={setQuery} favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag}/>}/>
      <Route path="/category/:category" element={<CategoryPage favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag}/>}/>
      <Route path="/product/:productId" element={<ProductDetails favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag} onNotify={notify}/>}/>
      <Route path="/cart" element={<Cart cart={cart} setCart={setCart} favorites={favorites} toggleFavorite={toggleFavorite} onNotify={notify}/>}/>
      <Route path="/checkout" element={<Checkout cart={cart} setCart={setCart} onNotify={notify}/>}/>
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
