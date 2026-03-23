/**
 * Cravin' — Global React Application
 * Rounded Font, Modern Gradients, JSX Powered.
 */

const { useState, useEffect, useMemo } = React;

const App = () => {
  // ===== CONFIG & STATE =====
  const API1 = '/api1';
  const API2 = '/api2';
  const API3 = '/api3';

  const [lang, setLang] = useState(localStorage.getItem('rf_lang') || 'fr');
  const [user, setUser] = useState(JSON.parse(localStorage.getItem('rf_user') || 'null'));
  const [token, setToken] = useState(localStorage.getItem('rf_token') || null);
  
  const [activeSection, setActiveSection] = useState('hero');
  const [isScrolled, setIsScrolled] = useState(false);
  const [loading, setLoading] = useState(false);
  const [authLoading, setAuthLoading] = useState(false);
  
  const [searchQuery, setSearchQuery] = useState('');
  const [cuisineFilter, setCuisineFilter] = useState('all');
  
  const [restaurants, setRestaurants] = useState([]);
  const [favorites, setFavorites] = useState([]);
  const [stats, setStats] = useState({ total_restaurants: 0 });
  
  const [showAuth, setShowAuth] = useState(false);
  const [authMode, setAuthMode] = useState('login');
  const [authForm, setAuthForm] = useState({ username: '', password: '' });

  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [showDetail, setShowDetail] = useState(false);
  const [reviews, setReviews] = useState([]);
  const [reviewForm, setReviewForm] = useState({ rating: 5, comment: '' });
  const [reviewLoading, setReviewLoading] = useState(false);

  const logoFileName = "Cravin'.png";

  // ===== i18n TRANSLATIONS =====
  const translations = {
    fr: {
      nav_home: "Accueil",
      nav_restaurants: "Restaurants",
      nav_favorites: "Favoris",
      hero_title: "Cravin', l'art de <br/><span>se faire plaisir</span>",
      hero_desc: "Trouve le restaurant qui correspond à ton envie du moment !",
      restaurants_available: "Restaurants disponibles",
      search_placeholder: "Une envie ? Un lieu ? Une cuisine ?",
      search_btn: "Découvrir",
      restaurants_list_title: "La Sélection Cravin'",
      favorites_title: "Mes lieux préférés",
      filter_all: "Tout",
      filter_rest: "Dîner",
      filter_cafe: "Cafés",
      filter_bar: "Bars",
      restaurant_label: "Établissement",
      address_unknown: "Adresse confidentielle",
      auth_login_tab: "Connexion",
      auth_register_tab: "Rejoindre",
      form_user: "Identifiant / Email",
      form_pass: "Mot de passe",
      auth_btn_login: "S'identifier",
      auth_btn_register: "Rejoindre",
      login_btn_nav: "Connexion",
      register_btn_nav: "S'inscrire",
      logout_btn: "Sortie",
      info_title: "Informations",
      rating_title: "Note Globale",
      reviews_section_title: "Avis de la communauté",
      no_reviews: "Aucun avis pour le moment. Soyez le premier !",
      add_review_title: "Partager votre expérience",
      review_placeholder: "Comment était votre repas ?",
      submit_review_btn: "Publier l'avis",
      toast_welcome: "Bienvenue, ",
      toast_logout: "À bientôt.",
      toast_login_error: "Vérifiez vos identifiants.",
      toast_register_success: "Compte créé !",
      toast_favorite_login: "Connectez-vous pour vos favoris.",
      no_restaurants: "Aucune pépite trouvée",
      no_restaurants_hint: "Affinez vos filtres ou tentez une autre recherche.",
      load_error: "Service momentanément indisponible"
    },
    en: {
      nav_home: "Home",
      nav_restaurants: "Restaurants",
      nav_favorites: "Favorites",
      hero_title: "Cravin', the art of <br/><span>fine delight</span>",
      hero_desc: "Find the spot that fits your mood, and discover your favorite food!",
      restaurants_available: "Restaurants available",
      search_placeholder: "A craving? A place? A cuisine?",
      search_btn: "Discover",
      restaurants_list_title: "The Cravin' Selection",
      favorites_title: "My favorite spots",
      filter_all: "All",
      filter_rest: "Dining",
      filter_cafe: "Cafes",
      filter_bar: "Bars",
      restaurant_label: "Establishment",
      address_unknown: "Address unknown",
      auth_login_tab: "Sign In",
      auth_register_tab: "Join us",
      form_user: "ID / Email",
      form_pass: "Password",
      auth_btn_login: "Sign In",
      auth_btn_register: "Register",
      login_btn_nav: "Login",
      register_btn_nav: "Sign Up",
      logout_btn: "Log out",
      info_title: "Information",
      rating_title: "Overall Rating",
      reviews_section_title: "Community Reviews",
      no_reviews: "No reviews yet. Be the first to share!",
      add_review_title: "Share your experience",
      review_placeholder: "How was your meal?",
      submit_review_btn: "Post review",
      toast_welcome: "Welcome, ",
      toast_logout: "See you soon.",
      toast_login_error: "Check credentials.",
      toast_register_success: "Account created!",
      toast_favorite_login: "Sign in to view favorites.",
      no_restaurants: "No gems found",
      no_restaurants_hint: "Refine labels or search terms.",
      load_error: "Service temporarily unavailable"
    }
  };

  const t = (key) => (translations[lang] && translations[lang][key]) || key;

  // ===== LOGIC =====
  useEffect(() => {
    localStorage.setItem('rf_lang', lang);
    if (activeSection === 'restaurants') fetchRestaurants();
    if (activeSection === 'favorites') fetchFavorites();
    fetchStats();
  }, [lang, activeSection, cuisineFilter]);

  useEffect(() => {
    const handleScroll = () => setIsScrolled(window.scrollY > 50);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const fetchStats = async () => {
    try {
      const res = await fetch(`${API1}/api/stats`);
      const data = await res.json();
      setStats(data.data || data);
    } catch (e) { console.error(e); }
  };

  const fetchRestaurants = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (searchQuery) params.set('q', searchQuery);
      if (cuisineFilter !== 'all') params.set('cuisine', cuisineFilter);
      const res = await fetch(`${API1}/api/restaurants?${params}`);
      const data = await res.json();
      setRestaurants(data.data || []);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const fetchFavorites = async () => {
    if (!user) return;
    setLoading(true);
    try {
      const res = await fetch(`${API2}/api/favorites/${user.id}`);
      const data = await res.json();
      setFavorites(data.data || []);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const handleAuth = async (e) => {
    e.preventDefault();
    setAuthLoading(true);
    const endpoint = authMode === 'login' ? `${API3}/auth/login` : `${API3}/auth/register`;
    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: authForm.username, email: authForm.username, password: authForm.password })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);

      if (authMode === 'login') {
        setToken(data.token);
        const newUser = { id: 1, username: authForm.username };
        setUser(newUser);
        localStorage.setItem('rf_token', data.token);
        localStorage.setItem('rf_user', JSON.stringify(newUser));
        setShowAuth(false);
      } else {
        setAuthMode('login');
      }
    } catch (err) { alert(err.message); }
    finally { setAuthLoading(false); }
  };

  const openDetail = async (res) => {
    setSelectedRestaurant(res);
    setShowDetail(true);
    setReviews([]);
    try {
      // Get reviews from API 2
      const response = await fetch(`${API2}/api/reviews/${res.osm_id}`);
      const data = await response.json();
      setReviews(data.data || []);
    } catch (e) { console.error("Review fetch failed", e); }
  };

  const submitReview = async (e) => {
    e.preventDefault();
    if (!user) { setShowAuth(true); return; }
    setReviewLoading(true);
    try {
      const res = await fetch(`${API2}/api/reviews`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: user.id,
          restaurant_osm_id: selectedRestaurant.osm_id,
          rating: parseInt(reviewForm.rating),
          comment: reviewForm.comment
        })
      });
      if (res.ok) {
        setReviewForm({ rating: 5, comment: '' });
        openDetail(selectedRestaurant); // Refresh
      }
    } catch (e) { console.error(e); }
    finally { setReviewLoading(true); setReviewLoading(false); }
  };

  const toggleFavorite = async (res) => {
    if (!user) { setShowAuth(true); return; }
    try {
      await fetch(`${API2}/api/favorites`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: user.id, restaurant_osm_id: res.osm_id })
      });
      fetchFavorites();
    } catch (e) { console.error(e); }
  };

  const toggleLang = () => setLang(lang === 'fr' ? 'en' : 'fr');
  
  const getEmoji = (cuisine) => {
    if (!cuisine) return '🍽️';
    const c = cuisine.toLowerCase();
    if (c.includes('pizza')) return '🍕';
    if (c.includes('burger')) return '🍔';
    if (c.includes('ital')) return '🍝';
    if (c.includes('french')) return '🥐';
    if (c.includes('japan') || c.includes('sushi')) return '🍣';
    if (c.includes('cafe')) return '☕';
    return '🍽️';
  };

  return (
    <div className="app-container">
      {/* ===== NAVBAR ===== */}
      <nav className={`navbar ${isScrolled ? 'scrolled' : ''}`}>
        <div className="inner-nav">
          <div className="logo-wrap" onClick={() => setActiveSection('hero')} style={{cursor: 'pointer'}}>
            <img src={logoFileName} alt="Cravin'" />
          </div>
          <div className="nav-links">
            <button className={`nav-btn ${activeSection === 'hero' ? 'active' : ''}`} onClick={() => setActiveSection('hero')}>{t('nav_home')}</button>
            <button className={`nav-btn ${activeSection === 'restaurants' ? 'active' : ''}`} onClick={() => setActiveSection('restaurants')}>{t('nav_restaurants')}</button>
            <button className={`nav-btn ${activeSection === 'favorites' ? 'active' : ''}`} onClick={() => setActiveSection('favorites')}>{t('nav_favorites')}</button>
          </div>
          <div className="nav-auth">
            {user ? (
              <div style={{display:'flex', alignItems:'center', gap: '2rem'}}>
                <span style={{fontWeight:800}}>{user.username}</span>
                <button className="btn-grad" style={{padding: '0.6rem 1.4rem', fontSize: '0.8rem'}} onClick={() => { setUser(null); localStorage.clear(); setActiveSection('hero'); }}>{t('logout_btn')}</button>
              </div>
            ) : (
              <button className="btn-grad" onClick={() => setShowAuth(true)}>{t('login_btn_nav')}</button>
            )}
          </div>
        </div>
      </nav>

      <main>
        {/* ===== HERO ===== */}
        {activeSection === 'hero' && (
          <section className="hero fade-in">
            <div className="hero-box">
              <div className="stats-badge fade-in">
                <span>{stats.total_restaurants || '—'}</span> {t('restaurants_available')}
              </div>
              <h1 className="hero-title" dangerouslySetInnerHTML={{ __html: t('hero_title') }}></h1>
              <p className="hero-desc">{t('hero_desc')}</p>
              <div className="search-container">
                <input 
                  type="text" 
                  className="search-input" 
                  placeholder={t('search_placeholder')} 
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  onKeyUp={(e) => e.key === 'Enter' && setActiveSection('restaurants')}
                />
                <button className="btn-grad" onClick={() => setActiveSection('restaurants')}>{t('search_btn')}</button>
              </div>
            </div>
          </section>
        )}

        {/* ===== RESTAURANTS ===== */}
        {activeSection === 'restaurants' && (
          <section className="section fade-in">
            <h2 className="section-head">{t('restaurants_list_title')}</h2>
            <div className="filters">
              {['all', 'restaurant', 'cafe', 'bar'].map(cid => (
                <button 
                  key={cid} 
                  className={`chip ${cuisineFilter === cid ? 'active' : ''}`} 
                  onClick={() => setCuisineFilter(cid)}
                >
                  {t(`filter_${cid}`)}
                </button>
              ))}
            </div>

            {loading ? (
              <div style={{textAlign:'center', padding: '4rem'}}>
                <i className="fas fa-spinner fa-spin fa-3x" style={{color: 'var(--grad-start)'}}></i>
              </div>
            ) : (
              <div className="grid">
                {restaurants.map((res, i) => (
                  <div className="card" key={res.id} style={{animationDelay: `${i * 0.1}s`}} onClick={() => openDetail(res)}>
                    <div className="card-img">{getEmoji(res.cuisine)}</div>
                    <h3 className="card-title">{res.name}</h3>
                    <div className="card-meta">
                      <div><i className="fas fa-map-marker-alt"></i> {res.address || t('address_unknown')}</div>
                      {res.phone && <div><i className="fas fa-phone"></i> {res.phone}</div>}
                    </div>
                    <div className="card-foot">
                      <div className="rating">
                        {res.rating ? `⭐ ${parseFloat(res.rating).toFixed(1)}` : ''}
                      </div>
                      <button 
                        className={`fav-btn ${favorites.some(f => f.restaurant_osm_id === res.osm_id) ? 'active' : ''}`}
                        onClick={(e) => { e.stopPropagation(); toggleFavorite(res); }}
                      >
                        <i className="fas fa-heart"></i>
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {/* ===== FAVORITES ===== */}
        {activeSection === 'favorites' && (
          <section className="section fade-in">
            <h2 className="section-head">{t('favorites_title')}</h2>
            {!user ? (
               <div style={{textAlign:'center', padding: '5rem', background:'var(--bg-glass)', borderRadius: '40px'}}>
                <h3 style={{marginBottom: '2rem'}}>{t('toast_favorite_login')}</h3>
                <button className="btn-grad" onClick={() => setShowAuth(true)}>{t('login_btn_nav')}</button>
              </div>
            ) : (
              <div className="grid">
                {favorites.map(res => (
                  <div className="card" key={res.id} onClick={() => openDetail(res)}>
                    <div className="card-img">{getEmoji(res.cuisine)}</div>
                    <h3 className="card-title">{res.name}</h3>
                    <div className="card-foot">
                      <div className="rating">
                        {res.rating ? `⭐ ${parseFloat(res.rating).toFixed(1)}` : ''}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}
      </main>

      {/* ===== DETAIL MODAL ===== */}
      {showDetail && selectedRestaurant && (
        <div className="overlay">
          <div className="modal-box" style={{maxWidth: '800px', padding: '0', overflow: 'hidden'}}>
            <div className="detail-header" style={{background: 'var(--gradient)', padding: '3rem', position: 'relative'}}>
              <h2 style={{fontSize: '2.5rem', marginBottom: '0.5rem'}}>{selectedRestaurant.name}</h2>
              <p style={{opacity: 0.8, fontWeight: 700}}>{selectedRestaurant.cuisine || t('restaurant_label')}</p>
              <button 
                onClick={() => setShowDetail(false)}
                style={{position:'absolute', top:'1.5rem', right:'1.5rem', background:'rgba(0,0,0,0.2)', border:'none', color:'white', width:'40px', height:'40px', borderRadius:'50%', cursor: 'pointer'}}
              >×</button>
            </div>
            
            <div className="modal-scroll" style={{maxHeight: '70vh', overflowY: 'auto', padding: '3rem'}}>
              <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '3rem', marginBottom: '3rem'}}>
                <div className="info-section">
                  <h4 style={{color: 'var(--grad-start)', marginBottom: '1.5rem', textTransform: 'uppercase'}}>{t('info_title')}</h4>
                  <div className="card-meta">
                    <div><i className="fas fa-map-marker-alt"></i> {selectedRestaurant.address}</div>
                    {selectedRestaurant.phone && <div><i className="fas fa-phone"></i> {selectedRestaurant.phone}</div>}
                    {selectedRestaurant.website && <div><i className="fas fa-globe"></i> <a href={selectedRestaurant.website} target="_blank" style={{color: 'inherit'}}>{selectedRestaurant.website}</a></div>}
                  </div>
                </div>
                <div className="review-stat">
                   <h4 style={{color: 'var(--grad-start)', marginBottom: '1.5rem', textTransform: 'uppercase'}}>{t('rating_title')}</h4>
                   <div style={{fontSize: '3rem', fontWeight: 800}}>
                    {selectedRestaurant.rating ? parseFloat(selectedRestaurant.rating).toFixed(1) : '--'} <span style={{fontSize: '1rem', color: 'rgba(255,255,255,0.4)'}}>/ 5.0</span>
                   </div>
                </div>
              </div>

              <div className="reviews-section">
                <h4 style={{borderTop: '1px solid var(--border-light)', paddingTop: '2rem', marginBottom: '2rem', fontSize: '1.2rem'}}>{t('reviews_section_title')} ({reviews.length})</h4>
                
                <div className="review-list" style={{marginBottom: '3rem'}}>
                  {reviews.length === 0 ? <p style={{opacity: 0.4}}>{t('no_reviews')}</p> : reviews.map(rev => (
                    <div key={rev.id} style={{background: 'var(--bg-glass)', padding: '1.5rem', borderRadius: '20px', marginBottom: '1rem'}}>
                      <div style={{display:'flex', justifyContent:'space-between', marginBottom: '0.5rem'}}>
                        <strong>{rev.username}</strong>
                        <span style={{color: '#ffca28'}}>⭐ {rev.rating}</span>
                      </div>
                      <p style={{opacity: 0.7}}>{rev.comment}</p>
                    </div>
                  ))}
                </div>

                <div className="add-review" style={{background: 'rgba(247, 173, 20, 0.05)', padding: '2rem', borderRadius: '30px'}}>
                  <h5 style={{marginBottom: '1.5rem'}}>{t('add_review_title')}</h5>
                  {!user ? (
                    <button className="nav-btn" onClick={() => setShowAuth(true)} style={{color: 'var(--grad-start)'}}>{t('login_btn_nav')}</button>
                  ) : (
                    <form onSubmit={submitReview}>
                      <div style={{display:'flex', gap: '1rem', marginBottom: '1rem'}}>
                        {[1,2,3,4,5].map(v => (
                          <button 
                            key={v} type="button" 
                            onClick={() => setReviewForm({...reviewForm, rating: v})}
                            style={{background: reviewForm.rating >= v ? 'var(--grad-start)' : 'var(--bg-glass)', border: 'none', color: 'white', padding: '0.5rem 1rem', borderRadius: '10px', cursor:'pointer'}}
                          >{v}</button>
                        ))}
                      </div>
                      <textarea 
                        className="input-round" style={{borderRadius: '15px', minHeight: '100px', marginBottom: '1rem'}} 
                        placeholder={t('review_placeholder')}
                        value={reviewForm.comment}
                        onChange={(e) => setReviewForm({...reviewForm, comment: e.target.value})}
                      ></textarea>
                      <button className="btn-grad" style={{width: '100%'}} disabled={reviewLoading}>
                        {reviewLoading ? <i className="fas fa-spinner fa-spin"></i> : t('submit_review_btn')}
                      </button>
                    </form>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ===== AUTH MODAL ===== */}
      {showAuth && (
        <div className="overlay">
          <div className="modal-box">
            <div style={{display:'flex', gap: '2rem', marginBottom: '3rem', justifyContent:'center'}}>
              <span 
                style={{cursor:'pointer', fontWeight: 800, color: authMode === 'login' ? 'var(--grad-start)' : 'rgba(255,255,255,0.2)'}}
                onClick={() => setAuthMode('login')}
              >{t('auth_login_tab')}</span>
              <span 
                style={{cursor:'pointer', fontWeight: 800, color: authMode === 'register' ? 'var(--grad-start)' : 'rgba(255,255,255,0.2)'}}
                onClick={() => setAuthMode('register')}
              >{t('auth_register_tab')}</span>
            </div>
            <form onSubmit={handleAuth}>
              <div className="form-group">
                <label>{t('form_user')}</label>
                <input 
                  type="text" className="input-round" required
                  value={authForm.username}
                  onChange={(e) => setAuthForm({...authForm, username: e.target.value})}
                />
              </div>
              <div className="form-group">
                <label>{t('form_pass')}</label>
                <input 
                  type="password" className="input-round" required
                  value={authForm.password}
                  onChange={(e) => setAuthForm({...authForm, password: e.target.value})}
                />
              </div>
              <button type="submit" className="btn-grad" style={{width:'100%', height:'65px'}} disabled={authLoading}>
                {authLoading ? <i className="fas fa-spinner fa-spin"></i> : (authMode === 'login' ? t('auth_btn_login') : t('auth_btn_register'))}
              </button>
            </form>
            <button 
              onClick={() => setShowAuth(false)}
              style={{position:'absolute', top:'1.5rem', right:'1.5rem', background:'none', border:'none', color:'rgba(255,255,255,0.2)', fontSize:'1.5rem', cursor: 'pointer'}}
            >×</button>
          </div>
        </div>
      )}

      {/* ===== LANG FAB ===== */}
      <div 
        className="lang-fab" 
        style={{position:'fixed', bottom:'2.5rem', left: '2.5rem', right: 'auto'}} 
        onClick={toggleLang}
      >
        <span className={`lang-tag ${lang === 'fr' ? 'active' : ''}`}>FR</span>
        <span style={{opacity:0.2}}>|</span>
        <span className={`lang-tag ${lang === 'en' ? 'active' : ''}`}>EN</span>
      </div>

      <footer style={{marginTop: 'auto'}}>
        <img src={logoFileName} alt="Cravin'" />
        <p>Cravin' © 2026 — L'Art Culinaire </p>
      </footer>
    </div>
  );
};

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<App />);
