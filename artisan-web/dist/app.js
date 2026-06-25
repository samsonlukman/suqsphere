    window.__SUQ_API__ = window.location.origin + '/api';
    const TOKEN_KEY = 'suqsphere_auth_token';
    const api = () => {
      const token = localStorage.getItem(TOKEN_KEY);
      const base = window.__SUQ_API__ + '/artisan';
      const req = async (path, opts = {}) => {
        const res = await fetch(base + path, {
          ...opts,
          headers: {
            'Content-Type': 'application/json',
            ...(token ? { Authorization: 'Token ' + token } : {}),
            ...(opts.headers || {}),
          },
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || data.error || res.statusText);
        return data;
      };
      return {
        login: async (u, p) => {
          const r = await fetch(window.__SUQ_API__ + '/login/', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: u, password: p }),
          });
          const d = await r.json();
          if (!r.ok) throw new Error(d.detail || 'Login failed');
          localStorage.setItem(TOKEN_KEY, d.token);
          return d;
        },
        logout: () => localStorage.removeItem(TOKEN_KEY),
        listExperts: (q) => req('/experts/?' + new URLSearchParams(q)),
        getExpert: (id) => req('/experts/' + id + '/'),
        listSkills: () => req('/skills/'),
        book: (body) => req('/book/', { method: 'POST', body: JSON.stringify(body) }),
        listBookings: (role) => req('/bookings/?direct_only=true&role=' + role),
        respond: (id, action) => req('/bookings/' + id + '/respond/', { method: 'POST', body: JSON.stringify({ action }) }),
        getProfile: () => req('/profile/'),
        updateProfile: (body) => req('/profile/', { method: 'PUT', body: JSON.stringify(body) }),
        createRequest: (body) => req('/requests/create/', { method: 'POST', body: JSON.stringify(body) }),
        listRequests: (q) => req('/requests/?' + new URLSearchParams(q)),
      };
    };

    let state = { tab: 'home', expertId: null, skills: [] };
    window.state = state;
    const app = document.getElementById('app');
    const authLink = document.getElementById('authLink');

    function isLoggedIn() { return !!localStorage.getItem(TOKEN_KEY); }
    function updateAuthLink() {
      authLink.textContent = isLoggedIn() ? 'Logout' : 'Login';
      authLink.onclick = (e) => {
        e.preventDefault();
        if (isLoggedIn()) { api().logout(); render(); }
        else { state.tab = 'login'; render(); }
      };
    }

    document.getElementById('tabNav').onclick = (e) => {
      const btn = e.target.closest('button[data-tab]');
      if (!btn) return;
      state.tab = btn.dataset.tab;
      state.expertId = null;
      document.querySelectorAll('nav.tabs button').forEach(b => b.classList.toggle('active', b === btn));
      render();
    };

    async function render() {
      updateAuthLink();
      try {
        if (state.tab === 'home') return renderHome();
        if (state.tab === 'experts') return state.expertId ? renderExpertDetail(state.expertId) : renderExperts();
        if (state.tab === 'bookings') return renderBookings();
        if (state.tab === 'profile') return renderProfile();
        if (state.tab === 'login') return renderLogin();
        if (state.tab === 'post') return renderPostRequest();
      } catch (err) {
        app.innerHTML = '<div class="card error">' + err.message + '</div>';
      }
    }

    function renderHome() {
      app.innerHTML = `
        <div class="hero"><h2>Local trades & experts</h2><p>Plumbers, electricians, mechanics — book directly or post a job request.</p></div>
        <div class="grid cols-2">
          <div class="card"><h3>Find experts</h3><p class="muted">Browse verified artisans by skill and location.</p><br><button class="btn" onclick="goTab('experts')">Browse directory</button></div>
          <div class="card"><h3>Post a job</h3><p class="muted">Broadcast to artisans in your area.</p><br><button class="btn outline" onclick="goTab('post')">Post request</button></div>
          <div class="card"><h3>Become an artisan</h3><p class="muted">Set up your profile and receive bookings.</p><br><button class="btn secondary" onclick="goTab('profile')">My profile</button></div>
          <div class="card"><h3>Get the app</h3><p class="muted">Full experience on iOS & Android.</p><br><a class="btn" href="/get-app/">Download SuqSphere</a></div>
        </div>`;
    }

    async function renderExperts() {
      app.innerHTML = '<p>Loading experts…</p>';
      const [experts, skills] = await Promise.all([
        api().listExperts({ sort: 'rating' }),
        state.skills.length ? state.skills : api().listSkills().then(s => { state.skills = s; return s; }),
      ]);
      const skillOpts = skills.map(s => `<option value="${s.id}">${s.name}</option>`).join('');
      app.innerHTML = `
        <div class="card">
          <label>Search</label><input id="exSearch" placeholder="Name or skill" />
          <label>Skill</label><select id="exSkill"><option value="">All</option>${skillOpts}</select>
          <button class="btn" id="exFilterBtn">Search</button>
        </div>
        <div id="exList"></div>`;
      const show = (list) => {
        document.getElementById('exList').innerHTML = list.length ? list.map(e => `
          <div class="card expert-row" data-id="${e.user_id}">
            ${e.avatar ? `<img class="avatar" src="${e.avatar}" />` : '<div class="avatar"></div>'}
            <div><strong>${e.name}</strong><br><span class="muted">${e.primary_skill?.name || ''} · ${e.city || ''}, ${e.state || ''}</span>
            ${e.rating ? `<br>★ ${e.rating}` : ''} ${e.hourly_rate ? `· ₦${Number(e.hourly_rate).toLocaleString()}/hr` : ''}</div>
          </div>`).join('') : '<p class="muted">No experts found.</p>';
        document.querySelectorAll('.expert-row').forEach(el => el.onclick = () => { state.expertId = +el.dataset.id; render(); });
      };
      show(experts);
      document.getElementById('exFilterBtn').onclick = async () => {
        const q = {};
        const s = document.getElementById('exSearch').value;
        const sk = document.getElementById('exSkill').value;
        if (s) q.search = s;
        if (sk) q.skill = sk;
        show(await api().listExperts(q));
      };
    }

    async function renderExpertDetail(id) {
      app.innerHTML = '<p>Loading…</p>';
      const e = await api().getExpert(id);
      const skillId = e.primary_skill?.id || e.skills?.[0]?.id;
      app.innerHTML = `
        <button class="btn outline" onclick="state.expertId=null;render()">← Back</button>
        <div class="card" style="margin-top:12px">
          <h2>${e.name}</h2>
          <p class="muted">${e.primary_skill?.name || ''} · ${[e.city,e.state].filter(Boolean).join(', ')}</p>
          ${e.rating ? `<p>★ ${e.rating} (${e.review_count || 0} reviews)</p>` : ''}
          ${e.hourly_rate ? `<p><strong>₦${Number(e.hourly_rate).toLocaleString()}/hr</strong></p>` : ''}
          <p style="margin-top:10px">${e.bio || ''}</p>
        </div>
        ${isLoggedIn() ? `
        <div class="card" id="bookForm">
          <h3>Book this expert</h3>
          <label>Title</label><input id="bTitle" />
          <label>Description</label><textarea id="bDesc" rows="3"></textarea>
          <label>Budget (₦)</label><input id="bBudget" type="number" />
          <label>State</label><input id="bState" value="${e.state || 'Lagos'}" />
          <label><input type="checkbox" id="bPolicy" /> I accept the SuqSphere platform policy</label>
          <br><br><button class="btn" id="bSubmit">Book now</button>
          <p class="error hidden" id="bErr"></p>
        </div>` : '<div class="card"><p>Please <a href="#" onclick="goTab(\'login\');return false">login</a> to book.</p></div>'}`;
      if (isLoggedIn()) {
        document.getElementById('bSubmit').onclick = async () => {
          const err = document.getElementById('bErr');
          try {
            if (!document.getElementById('bPolicy').checked) throw new Error('Accept platform policy');
            await api().book({
              expert_user_id: id, skill_id: skillId,
              title: document.getElementById('bTitle').value,
              description: document.getElementById('bDesc').value,
              budget: document.getElementById('bBudget').value,
              state: document.getElementById('bState').value,
              policy_accepted: true,
            });
            alert('Booking sent! Check My Bookings.');
            state.tab = 'bookings'; render();
          } catch (ex) { err.textContent = ex.message; err.classList.remove('hidden'); }
        };
      }
    }

    async function renderBookings() {
      if (!isLoggedIn()) { app.innerHTML = '<div class="card">Please <a href="#" onclick="goTab(\'login\');return false">login</a>.</div>'; return; }
      app.innerHTML = '<p>Loading bookings…</p>';
      const [client, expert] = await Promise.all([api().listBookings('client'), api().listBookings('expert')]);
      const row = (g, asExpert) => `
        <div class="card">
          <strong>${g.title}</strong><br>
          <span class="badge">${g.hire_status || g.status}</span>
          <span class="muted"> · ₦${Number(g.budget).toLocaleString()}</span>
          ${asExpert && g.hire_status === 'requested' ? `
            <div style="margin-top:10px">
              <button class="btn" onclick="respondBooking(${g.id},'accept')">Accept</button>
              <button class="btn outline" onclick="respondBooking(${g.id},'decline')">Decline</button>
            </div>` : ''}
        </div>`;
      app.innerHTML = `
        <h3 style="margin-bottom:12px">As client</h3>${client.length ? client.map(g => row(g,false)).join('') : '<p class="muted">No bookings yet. <a href="#" onclick="goTab(\'experts\');return false">Find an expert</a></p>'}
        <h3 style="margin:20px 0 12px">As expert</h3>${expert.length ? expert.map(g => row(g,true)).join('') : '<p class="muted">No expert bookings yet.</p>'}`;
    }

    window.respondBooking = async (id, action) => {
      await api().respond(id, action);
      render();
    };

    async function renderProfile() {
      if (!isLoggedIn()) { app.innerHTML = '<div class="card">Please <a href="#" onclick="goTab(\'login\');return false">login</a> to manage your artisan profile.</div>'; return; }
      const [profile, skills] = await Promise.all([api().getProfile(), api().listSkills()]);
      const skillChecks = skills.map(s => {
        const on = (profile.skills || []).some(sk => sk.id === s.id);
        return `<label><input type="checkbox" name="skill" value="${s.id}" ${on?'checked':''}/> ${s.name}</label>`;
      }).join('');
      app.innerHTML = `
        <div class="card"><h3>Artisan profile</h3>
          <label>State</label><input id="pState" value="${profile.state || ''}" />
          <label>City</label><input id="pCity" value="${profile.city || ''}" />
          <label>Phone</label><input id="pPhone" value="${profile.phone || ''}" />
          <label>About your skills</label><textarea id="pDesc" rows="3">${profile.skills_description || ''}</textarea>
          <label>Skills</label>${skillChecks}
          <br><button class="btn" id="pSave">Save profile</button>
        </div>`;
      document.getElementById('pSave').onclick = async () => {
        const skill_ids = [...document.querySelectorAll('input[name=skill]:checked')].map(c => +c.value);
        await api().updateProfile({
          state: document.getElementById('pState').value,
          city: document.getElementById('pCity').value,
          phone: document.getElementById('pPhone').value,
          skills_description: document.getElementById('pDesc').value,
          skill_ids, is_active: true,
        });
        alert('Profile saved!');
      };
    }

    function renderLogin() {
      app.innerHTML = `<div class="card" style="max-width:400px;margin:40px auto">
        <h3>Login to SuqSphere</h3>
        <label>Username or email</label><input id="lUser" />
        <label>Password</label><input id="lPass" type="password" />
        <button class="btn" id="lBtn">Login</button>
        <p class="error hidden" id="lErr"></p>
      </div>`;
      document.getElementById('lBtn').onclick = async () => {
        try {
          await api().login(document.getElementById('lUser').value, document.getElementById('lPass').value);
          state.tab = 'home'; render();
        } catch (ex) { const e=document.getElementById('lErr'); e.textContent=ex.message; e.classList.remove('hidden'); }
      };
    }

    async function renderPostRequest() {
      if (!isLoggedIn()) { app.innerHTML = '<div class="card">Please <a href="#" onclick="goTab(\'login\');return false">login</a>.</div>'; return; }
      const skills = state.skills.length ? state.skills : await api().listSkills();
      state.skills = skills;
      app.innerHTML = `<div class="card"><h3>Post a job request</h3>
        <label>Skill</label><select id="rSkill">${skills.map(s=>`<option value="${s.id}">${s.name}</option>`).join('')}</select>
        <label>State</label><input id="rState" value="Lagos" />
        <label>City</label><input id="rCity" />
        <label>Your name</label><input id="rName" />
        <label>Email</label><input id="rEmail" type="email" />
        <label>Phone</label><input id="rPhone" />
        <label>Message</label><textarea id="rMsg" rows="3"></textarea>
        <button class="btn" id="rSubmit">Submit request</button></div>`;
      document.getElementById('rSubmit').onclick = async () => {
        await api().createRequest({
          skill_id: +document.getElementById('rSkill').value,
          country: 'Nigeria', state: document.getElementById('rState').value,
          city: document.getElementById('rCity').value,
          client_name: document.getElementById('rName').value,
          client_email: document.getElementById('rEmail').value,
          client_phone: document.getElementById('rPhone').value,
          message: document.getElementById('rMsg').value,
        });
        alert('Request posted! Matched artisans will be notified.');
        state.tab = 'home'; render();
      };
    }

    window.goTab = (t) => { state.tab = t; state.expertId = null;
      document.querySelectorAll('nav.tabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === t));
      render();
    };

    window.render = render;
    render();
