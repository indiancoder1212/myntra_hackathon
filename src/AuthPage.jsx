import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowRight, LockKeyhole, UserRound } from "lucide-react";
import { useAuth } from "./AuthContext";

export function AuthPage() {
  const { user, loading, login, register } = useAuth();
  const [params] = useSearchParams();
  const [mode, setMode] = useState(params.get("mode") === "register" ? "register" : "login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  if (loading) return <div className="content auth-page"><p>Checking your session…</p></div>;
  if (user) return <Navigate to="/profile" replace/>;

  const submit = async event => {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "register") await register({ email, password, username: username || null, display_name: displayName || null });
      else await login({ email, password });
      navigate("/profile", { replace: true });
    } catch (err) {
      setError(err.message || "Could not sign in. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return <section className="content auth-page">
    <div className="auth-card panel">
      <span className="eyebrow">WELCOME TO AUDEGENCY</span>
      <h1>{mode === "login" ? "Welcome back" : "Create your account"}</h1>
      <p>{mode === "login" ? "Sign in to sync your wishlist, cart and style profile." : "Create an account to save your style journey across devices."}</p>
      <form onSubmit={submit}>
        {mode === "register" && <>
          <label>Display name<input value={displayName} onChange={e=>setDisplayName(e.target.value)} maxLength={80} placeholder="How should we address you?"/></label>
          <label>Username<input value={username} onChange={e=>setUsername(e.target.value.replace(/[^a-zA-Z0-9_]/g,""))} minLength={3} maxLength={30} placeholder="Choose a username"/></label>
        </>}
        <label>Email address<input type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></label>
        <label>Password<input type="password" autoComplete={mode==="login"?"current-password":"new-password"} required minLength={mode==="register"?10:1} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)} placeholder={mode==="register"?"At least 10 characters":"Your password"}/></label>
        {error && <p className="auth-error" role="alert">{error}</p>}
        <button className="button pink auth-submit" disabled={busy}>{busy?"Please wait…":mode==="login"?"Sign in":"Create account"} <ArrowRight size={16}/></button>
      </form>
      <button className="auth-switch" type="button" onClick={()=>{setMode(mode==="login"?"register":"login");setError("");}}>
        {mode==="login"?"New to AUDEGENCY? Create an account":"Already have an account? Sign in"}
      </button>
      <Link className="auth-back" to="/">Continue browsing without signing in</Link>
      <small><LockKeyhole size={13}/> Your session tokens are kept in this browser tab's session storage.</small>
    </div>
  </section>;
}
