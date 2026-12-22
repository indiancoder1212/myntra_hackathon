import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Header, BottomNav, Footer } from "./components";
import { Home, Explore, CategoryPage, ProductDetails } from "./pages";
import { AIStylist, Community, CreatorStudio, Profile, SmartFit, StyleStudio } from "./newPages";
import { Cart } from "./Cart";
import { OutfitDetails } from "./OutfitDetails";

export default function App() {
  const [query, setQuery] = useState("");
  const [favorites, setFavorites] = useState([]);
  const [cart, setCart] = useState(() => { try { return JSON.parse(localStorage.getItem("audegency-cart") || "[]"); } catch { return []; } });
  const bagCount = cart.reduce((sum, line) => sum + line.quantity, 0);
  const [toast, setToast] = useState("");
  useEffect(() => {
    if (!toast) return;
    const id = window.setTimeout(() => setToast(""), 2600);
    return () => window.clearTimeout(id);
  }, [toast]);
  const notify = message => setToast(message);
  const toggleFavorite = id => setFavorites(old => old.includes(id) ? old.filter(x => x !== id) : [...old, id]);
  const addToBag = product => { setBagCount(n => n + 1); notify(product.name + " added to your bag"); };
  return <div className="app-shell">
    <Header query={query} setQuery={setQuery} bagCount={bagCount}/>
    <main><Routes>
      <Route path="/" element={<Home favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag}/>}/>
      <Route path="/explore" element={<Explore query={query} setQuery={setQuery} favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag}/>}/>
      <Route path="/category/:category" element={<CategoryPage favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag}/>}/>
      <Route path="/product/:productId" element={<ProductDetails favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag} onNotify={notify}/>}/>
      <Route path="/cart" element={<Cart cart={cart} setCart={setCart} favorites={favorites} toggleFavorite={toggleFavorite} onNotify={notify}/>}/>
      <Route path="/outfit/:outfitId" element={<OutfitDetails onNotify={notify} addToBag={addToBag}/>}/>
      <Route path="/studio" element={<StyleStudio favorites={favorites} toggleFavorite={toggleFavorite} addToBag={addToBag} onNotify={notify}/>}/>\n      <Route path="/creator-studio" element={<CreatorStudio onNotify={notify}/>}/>
      <Route path="/smart-fit" element={<SmartFit onNotify={notify}/>}/>
      <Route path="/ai" element={<AIStylist onNotify={notify}/>}/>
      <Route path="/community" element={<Community onNotify={notify}/>}/>
      <Route path="/profile" element={<Profile favorites={favorites} onNotify={notify}/>}/>
      <Route path="/lookbooks" element={<Community onNotify={notify}/>}/>
      <Route path="*" element={<Navigate to="/" replace/>}/>
    </Routes></main>
    <Footer/><BottomNav/>
    {toast && <div className="toast" role="status">{toast}</div>}
  </div>;
}
