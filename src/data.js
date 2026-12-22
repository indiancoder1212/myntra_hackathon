const photo = (id, w=760) => `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${w}&q=85`;
export let products = [
 {id:"roadster-hoodie",brand:"Roadster",name:"Men's Hooded Sweatshirt",category:"Tops",occasion:["Casual","Travel"],department:"Men",price:1399,mrp:1999,rating:4.5,reviews:"2.3k",badge:"−30%",image:photo("photo-1556821840-3a63f95609a7"),sizes:["S","M","L","XL"]},
 {id:"libas-kurta",brand:"Libas",name:"Embroidered Kurta Set",category:"Ethnic",occasion:["Ethnic","Festive"],department:"Women",price:1499,mrp:1999,rating:4.4,reviews:"1.8k",badge:"−25%",image:photo("photo-1610030469983-98e550d6193c"),sizes:["S","M","L","XL"]},
 {id:"hm-black-shirt",brand:"H&M",name:"Regular Fit Black Shirt",category:"Tops",occasion:["Party","Office"],department:"Men",price:1799,mrp:2299,rating:4.6,reviews:"4.2k",badge:"Bestseller",image:photo("photo-1598033129183-c4f50c736f10"),sizes:["S","M","L","XL"]},
 {id:"anouk-saree",brand:"Anouk",name:"Woven Festive Saree",category:"Ethnic",occasion:["Ethnic","Festive"],department:"Women",price:2399,mrp:2999,rating:4.5,reviews:"1.1k",badge:"−20%",image:photo("photo-1610030469668-93510a17fcca"),sizes:["Free Size"]},
 {id:"mango-blazer",brand:"Mango",name:"Relaxed Tailored Blazer",category:"Tops",occasion:["Office","Party"],department:"Women",price:3299,mrp:4299,rating:4.7,reviews:"840",badge:"New",image:photo("photo-1591369822096-ffd140ec948f"),sizes:["XS","S","M","L"]},
 {id:"dressberry-dress",brand:"DressBerry",name:"Floral Midi Dress",category:"Dresses",occasion:["Party","Casual"],department:"Women",price:1899,mrp:2499,rating:4.3,reviews:"960",badge:"−24%",image:photo("photo-1539109136881-3be0616acf4b"),sizes:["XS","S","M","L"]},
 {id:"levis-denim",brand:"Levi's",name:"Classic Straight Fit Jeans",category:"Bottoms",occasion:["Casual","Travel"],department:"Men",price:2499,mrp:3199,rating:4.6,reviews:"2.7k",badge:"−22%",image:photo("photo-1542272604-787c3835535d"),sizes:["30","32","34","36"]},
 {id:"puma-sneakers",brand:"Puma",name:"Everyday Retro Sneakers",category:"Footwear",occasion:["Casual","Travel"],department:"Unisex",price:2799,mrp:3999,rating:4.5,reviews:"1.4k",badge:"−30%",image:photo("photo-1542291026-7eec264c27ff"),sizes:["7","8","9","10"]},
 {id:"voyage-sunglasses",brand:"Voyage",name:"Everyday Tinted Sunglasses",category:"Accessories",occasion:["Travel","Casual"],department:"Unisex",price:899,mrp:1299,rating:4.2,reviews:"510",badge:"−30%",image:photo("photo-1511499767150-a48a237f0083"),sizes:["Free Size"]},
 {id:"caprese-bag",brand:"Caprese",name:"Structured Everyday Tote",category:"Bags",occasion:["Office","Casual"],department:"Women",price:2199,mrp:2799,rating:4.4,reviews:"730",badge:"−21%",image:photo("photo-1584917865442-de89df76afd3"),sizes:["Free Size"]},
 {id:"only-trousers",brand:"ONLY",name:"High-Rise Wide Leg Trousers",category:"Bottoms",occasion:["Office","Party"],department:"Women",price:1699,mrp:2199,rating:4.3,reviews:"620",badge:"−23%",image:photo("photo-1506629905607-d9a5a3d2a4b1"),sizes:["XS","S","M","L"]},
 {id:"bata-loafers",brand:"Bata",name:"Minimal Leather Loafers",category:"Footwear",occasion:["Office","Festive"],department:"Men",price:1999,mrp:2599,rating:4.4,reviews:"440",badge:"−23%",image:photo("photo-1531310197839-ccf54634509e"),sizes:["7","8","9","10"]}
];
export const categories = ["All","Tops","Bottoms","Dresses","Ethnic","Footwear","Accessories","Bags"];
export const occasions = [
 {name:"Casual",image:photo("photo-1529139574466-a303027c1d8b",520)},
 {name:"Ethnic",image:photo("photo-1610030469983-98e550d6193c",520)},
 {name:"Party",image:photo("photo-1539109136881-3be0616acf4b",520)},
 {name:"Office",image:photo("photo-1591369822096-ffd140ec948f",520)},
 {name:"Travel",image:photo("photo-1515886657613-9f3515b0c78f",520)},
 {name:"Festive",image:photo("photo-1610030469668-93510a17fcca",520)}
];
export const lookbooks = [
 {title:"Casual Edit",subtitle:"Easy everyday layers",image:photo("photo-1515886657613-9f3515b0c78f",600),occasion:"Casual"},
 {title:"Ethnic Edit",subtitle:"Tradition, reimagined",image:photo("photo-1610030469983-98e550d6193c",600),occasion:"Ethnic"},
 {title:"Party Edit",subtitle:"Made for the spotlight",image:photo("photo-1539109136881-3be0616acf4b",600),occasion:"Party"},
 {title:"Office Edit",subtitle:"A sharper point of view",image:photo("photo-1591369822096-ffd140ec948f",600),occasion:"Office"}
];

export function replaceCatalogProducts(nextProducts) {
  if (Array.isArray(nextProducts) && nextProducts.length) products = nextProducts;
}
