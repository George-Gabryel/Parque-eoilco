"""
app.py — Interface unificada Streamlit para o Sistema de Gestão Eólica
Execução: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json, re
from banco import Session, engine, iniciar_banco
from modelos import Usuario, Drone, Parque, Turbina, Ocorrencia, Relatorio

# ── Inicialização ─────────────────────────────────────────────
iniciar_banco()

# ── Session state — garante que as chaves sempre existam ─────
for _k, _v in {"logado": False, "usuario": None,
                "perfil": None, "email": None}.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

# ── Permissões por perfil ─────────────────────────────────────
# Define quais páginas cada perfil pode ver no menu lateral
MENUS_PERMITIDOS = {
    "Cliente":     [" Dashboard", " Relatórios"],
    "Funcionário": [" Dashboard", " Usuários", " Drones",
                    " Parques Eólicos", " Turbinas",
                    " Ocorrências", " Relatórios"],
    "Gerente":     [" Dashboard", " Usuários", " Drones",
                    " Parques Eólicos", " Turbinas",
                    " Ocorrências", " Relatórios"],
}

BADGE = {
    "Cliente":     ("", "#1a6bbf"),
    "Funcionário": ("", "#b8860b"),
    "Gerente":     ("", "#1a7a3c"),
}

def _perfil_atual():
    return st.session_state.get("perfil", "")

def _pode(pagina: str) -> bool:
    """Retorna True se o perfil logado tem acesso à página."""
    return pagina in MENUS_PERMITIDOS.get(_perfil_atual(), [])

# ── Tela de login ─────────────────────────────────────────────
def page_login():
    st.markdown("""
    <style>
    [data-testid="stAppViewContainer"] { background: #07111d; }
    .login-box { background:#0d1b2a; border:1px solid #1e3a52;
                 border-radius:16px; padding:40px 36px 32px; }
    .login-title { color:#7ecfff; font-size:36px; font-weight:800;
                   text-align:center; margin-bottom:4px; }
    .login-sub   { color:#8ca9c0; font-size:14px; text-align:center;
                   margin-bottom:28px; }
    </style>""", unsafe_allow_html=True)

    _, centro, _ = st.columns([1, 1.4, 1])
    with centro:
        st.markdown('<div class="login-box">', unsafe_allow_html=True)
        st.markdown('<p class="login-title"> Sistema Eólico</p>', unsafe_allow_html=True)
        st.markdown('<p class="login-sub">Faça login para continuar</p>', unsafe_allow_html=True)

        with st.form("form_login", clear_on_submit=False):
            email = st.text_input("  E-mail")
            senha = st.text_input("  Senha", type="password")
            entrar = st.form_submit_button("Entrar →", use_container_width=True)

        if entrar:
            if not email or not senha:
                st.error("Preencha e-mail e senha.")
            else:
                with Session() as s:
                    u = s.query(Usuario).filter_by(
                            email=email, senha=senha).first()
                if u:
                    st.session_state.logado   = True
                    st.session_state.usuario  = u.usuario
                    st.session_state.perfil   = u.tipo_perfil
                    st.session_state.email    = u.email
                    st.rerun()
                else:
                    st.error(" E-mail ou senha incorretos.")

        st.markdown("---")
        st.caption("Não possui cadastro? Solicite ao Gerente do sistema.")
        st.markdown('</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# SE NÃO ESTIVER LOGADO: mostra só o login e para a execução
# ─────────────────────────────────────────────────────────────
if not st.session_state.logado:
    page_login()
    st.stop()

# ── Helpers ──────────────────────────────────────────────────
_j   = lambda lst: json.dumps(lst, ensure_ascii=False)
_pj  = lambda s: json.loads(s) if s else []
_df  = lambda tabela: pd.read_sql_table(tabela, engine)

def _email_ok(e): return bool(re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', e))
def _tel_ok(t):   return bool(re.match(r'^(\d{2})\s?(9?\d{4})-?(\d{4})$', t))
def _impacto(dt, cap, custo):
    kwh = dt * cap * 1000
    return round(kwh, 2), round(kwh * custo, 2)
def _cls_ef(ef):
    return " EXCELENTE" if ef>=80 else " BOA" if ef>=60 else " REGULAR" if ef>=40 else " CRÍTICA"

# ── Configuração de página ────────────────────────────────────
st.set_page_config(
    page_title="Sistema de Gestão Eólica",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
  section[data-testid="stSidebar"] { background: #0d1b2a; }
  section[data-testid="stSidebar"] * { color: #e0f0ff !important; }
  .metric-card { background:#1a2f45; border-radius:10px; padding:16px 20px;
                 margin:4px 0; border-left:4px solid #00aaff; }
  .metric-card h3 { color:#7ecfff; font-size:13px; margin:0; font-weight:500; }
  .metric-card p  { color:#ffffff; font-size:28px; margin:4px 0 0; font-weight:700; }
  div[data-testid="stForm"] { background:#111f2e; border-radius:10px;
                               padding:20px; border:1px solid #1e3a52; }
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
#  SIDEBAR
# ═══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("##  Gestão Eólica")
    st.markdown("---")

    # ── Cartão do usuário logado ──────────────────────────────
    perfil  = _perfil_atual()
    icone, cor = BADGE.get(perfil, ("","#555"))
    st.markdown(f"""
    <div style="background:#0d1b2a;border:1px solid #1e3a52;
                border-radius:10px;padding:12px 14px;margin-bottom:8px;">
        <div style="font-size:13px;color:#8ca9c0;">Usuário logado</div>
        <div style="font-size:16px;font-weight:700;color:#e0f0ff;
                    margin:4px 0;">
            {st.session_state.usuario}
        </div>
        <div style="display:inline-block;background:{cor}22;
                    border:1px solid {cor};border-radius:20px;
                    padding:2px 10px;font-size:12px;color:{cor};">
            {icone} {perfil}
        </div>
    </div>""", unsafe_allow_html=True)

    # ── Navegação filtrada por perfil ─────────────────────────
    menus = MENUS_PERMITIDOS.get(perfil, [])
    pagina = st.radio("**Navegação**", menus,
                      label_visibility="collapsed")

    st.markdown("---")

    # ── Logout ────────────────────────────────────────────────
    if st.button(" Sair", use_container_width=True):
        for k in ["logado","usuario","perfil","email"]:
            st.session_state[k] = None if k != "logado" else False
        st.rerun()

    st.caption("SQLite · SQLAlchemy · Pandas · Streamlit")

# ═══════════════════════════════════════════════════════════════
#  DASHBOARD
# ═══════════════════════════════════════════════════════════════
def page_dashboard():
    st.title(" Dashboard Geral")

    df_p = _df("parques"); df_t = _df("turbinas")
    df_o = _df("ocorrencias"); df_r = _df("relatorios")
    df_d = _df("drones"); df_u = _df("usuarios")

    # ── KPIs ─────────────────────────────────────────────────
    c1,c2,c3,c4,c5,c6 = st.columns(6)
    for col, label, val, icon in [
        (c1,"Parques",   len(df_p), ""),
        (c2,"Turbinas",  len(df_t), ""),
        (c3,"Drones",    len(df_d), ""),
        (c4,"Ocorrências",len(df_o),""),
        (c5,"Relatórios",len(df_r), ""),
        (c6,"Usuários",  len(df_u), ""),
    ]:
        col.markdown(f"""<div class="metric-card">
            <h3>{icon} {label}</h3><p>{val}</p></div>""", unsafe_allow_html=True)

    st.markdown("---")
    col_a, col_b = st.columns(2)

    # ── Eficiência dos parques ────────────────────────────────
    with col_a:
        st.subheader(" Eficiência dos Parques (%)")
        if not df_p.empty:
            fig = px.bar(df_p, x="id", y="eficiencia", color="eficiencia",
                         color_continuous_scale="Blues", text_auto=True,
                         labels={"id":"Parque","eficiencia":"Eficiência (%)"},
                         range_y=[0,100])
            fig.update_layout(showlegend=False, margin=dict(t=10,b=10),
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Nenhum parque cadastrado.")

    # ── Status das turbinas ───────────────────────────────────
    with col_b:
        st.subheader(" Status das Turbinas")
        if not df_t.empty:
            cts = df_t["status"].value_counts().reset_index()
            cts.columns = ["Status","Qtd"]
            fig = px.pie(cts, names="Status", values="Qtd",
                         color_discrete_sequence=["#00b4d8","#f4a261","#e63946"])
            fig.update_layout(margin=dict(t=10,b=10),
                              paper_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Nenhuma turbina cadastrada.")

    col_c, col_d = st.columns(2)

    # ── Eficácia de dispersão por método ─────────────────────
    with col_c:
        st.subheader(" Eficácia de Dispersão por Método")
        if not df_o.empty:
            grp = df_o.groupby("metodo_dispersao")["eficacia"].mean().round(1).reset_index()
            fig = px.bar(grp, x="metodo_dispersao", y="eficacia",
                         text_auto=True, color="eficacia",
                         color_continuous_scale="Greens",
                         labels={"metodo_dispersao":"Método","eficacia":"Eficácia média (%)"},
                         range_y=[0,100])
            fig.update_layout(showlegend=False, margin=dict(t=10,b=10),
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              font_color="#cdd9e5", xaxis_tickangle=-20)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Nenhuma ocorrência registrada.")

    # ── Economia por parque ───────────────────────────────────
    with col_d:
        st.subheader(" Economia Estimada por Parque (R$)")
        if not df_r.empty:
            grp = df_r.groupby("id_parque")["economia_estimada"].sum().reset_index()
            fig = px.bar(grp, x="id_parque", y="economia_estimada",
                         text_auto=True, color="economia_estimada",
                         color_continuous_scale="Purples",
                         labels={"id_parque":"Parque","economia_estimada":"Economia (R$)"})
            fig.update_layout(showlegend=False, margin=dict(t=10,b=10),
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Nenhum relatório cadastrado.")

# ═══════════════════════════════════════════════════════════════
#  USUÁRIOS
# ═══════════════════════════════════════════════════════════════
def page_usuarios():
    st.title(" Usuários")
    t_cad, t_list, t_upd, t_del = st.tabs([" Cadastrar"," Listar"," Atualizar","Remover"])

    with t_cad:
        st.subheader("Cadastrar Novo Usuário")
        with st.form("f_usr_cad"):
            c1,c2 = st.columns(2)
            nome    = c1.text_input("Nome de usuário")
            email   = c2.text_input("E-mail")
            tel     = c1.text_input("Telefone (ex: 81973169780)")
            senha   = c2.text_input("Senha", type="password")
            perfil  = st.selectbox("Tipo de perfil", ["Cliente","Funcionário","Gerente"])
            if st.form_submit_button(" Cadastrar", use_container_width=True):
                if not nome: st.error("Nome obrigatório.")
                elif not _email_ok(email): st.error("E-mail inválido.")
                elif not _tel_ok(tel): st.error("Telefone inválido.")
                elif len(senha) < 4: st.error("Senha muito curta (mín. 4 caracteres).")
                else:
                    with Session() as s:
                        if s.query(Usuario).filter_by(email=email).first():
                            st.error("E-mail já cadastrado.")
                        else:
                            s.add(Usuario(usuario=nome,email=email,telefone=tel,
                                          senha=senha,tipo_perfil=perfil))
                            s.commit(); st.success(f" Usuário '{nome}' cadastrado!")

    with t_list:
        st.subheader("Usuários Cadastrados")
        df = _df("usuarios")
        if df.empty: st.info("Nenhum usuário cadastrado.")
        else:
            st.dataframe(df[["id","usuario","email","telefone","tipo_perfil"]],
                         use_container_width=True, hide_index=True)

    with t_upd:
        st.subheader("Atualizar Usuário")
        df = _df("usuarios")
        if df.empty: st.info("Nenhum usuário cadastrado."); return
        sel = st.selectbox("Selecione o e-mail", df["email"].tolist(), key="upd_usr")
        with Session() as s:
            u = s.query(Usuario).filter_by(email=sel).first()
            if u:
                with st.form("f_usr_upd"):
                    c1,c2 = st.columns(2)
                    novo_nome  = c1.text_input("Nome",   value=u.usuario)
                    novo_tel   = c2.text_input("Telefone",value=u.telefone)
                    novo_perfil= st.selectbox("Perfil",
                                              ["Cliente","Funcionário","Gerente"],
                                              index=["Cliente","Funcionário","Gerente"].index(u.tipo_perfil)
                                              if u.tipo_perfil in ["Cliente","Funcionário","Gerente"] else 0)
                    if st.form_submit_button(" Salvar alterações", use_container_width=True):
                        u.usuario=novo_nome; u.telefone=novo_tel; u.tipo_perfil=novo_perfil
                        s.commit(); st.success(" Usuário atualizado!")

    with t_del:
        st.subheader("Remover Usuário")
        df = _df("usuarios")
        if df.empty: st.info("Nenhum usuário."); return
        sel  = st.selectbox("Selecione o e-mail", df["email"].tolist(), key="del_usr")
        senha_conf = st.text_input("Confirme sua senha para remover", type="password")
        if st.button("🗑️ Remover", type="primary"):
            with Session() as s:
                u = s.query(Usuario).filter_by(email=sel).first()
                if not u: st.error("Não encontrado.")
                elif u.senha != senha_conf: st.error("Senha incorreta.")
                else: s.delete(u); s.commit(); st.success(f" Usuário '{u.usuario}' removido!")

# ═══════════════════════════════════════════════════════════════
#  DRONES
# ═══════════════════════════════════════════════════════════════
def page_drones():
    st.title(" Drones")
    t_cad,t_list,t_stats,t_upd,t_del = st.tabs(
        [" Cadastrar"," Listar"," Estatísticas"," Atualizar"," Remover"])

    with t_cad:
        st.subheader("Cadastrar Novo Drone")
        with st.form("f_drone_cad"):
            c1,c2 = st.columns(2)
            did     = c1.text_input("ID do drone (ex: DRONE-001)").upper()
            nome    = c2.text_input("Nome / Modelo")
            modulos = c1.text_input("Módulos instalados (separados por vírgula)")
            sensores= c2.text_input("Sensores instalados (separados por vírgula)")
            bateria = c1.slider("Bateria LiPo inicial (%)", 0, 100, 80)
            limite  = c2.number_input("Limite de voo (metros)", min_value=1, value=120)
            posicao = st.text_input("Posição GNSS inicial (ex: -8.06, -34.87, 50m)")
            if st.form_submit_button(" Cadastrar", use_container_width=True):
                if not did: st.error("ID obrigatório.")
                elif not nome: st.error("Nome obrigatório.")
                else:
                    with Session() as s:
                        if s.query(Drone).filter_by(id=did).first():
                            st.error(f"ID '{did}' já cadastrado.")
                        else:
                            mods = [m.strip() for m in modulos.split(",") if m.strip()]
                            sens = [x.strip() for x in sensores.split(",") if x.strip()]
                            s.add(Drone(id=did,nome=nome,modulos=_j(mods),sensores=_j(sens),
                                        bateria_lipo=bateria,posicao_gnss=posicao,
                                        limite_voo=int(limite),alerta_rede=False,
                                        rotas_percorridas=_j([]),status="ativo"))
                            s.commit(); st.success(f" Drone '{did}' cadastrado!")

    with t_list:
        st.subheader("Drones Cadastrados")
        df = _df("drones")
        if df.empty: st.info("Nenhum drone cadastrado.")
        else:
            disp = df[["id","nome","bateria_lipo","limite_voo","status","alerta_rede"]].copy()
            disp.columns = ["ID","Nome","Bateria (%)","Limite Voo (m)","Status","Alerta Rede"]
            st.dataframe(disp, use_container_width=True, hide_index=True)
            st.markdown("---")
            sel = st.selectbox("Ver telemetria de:", df["id"].tolist())
            with Session() as s:
                d = s.query(Drone).filter_by(id=sel).first()
                if d:
                    c1,c2,c3 = st.columns(3)
                    c1.metric("Bateria LiPo", f"{d.bateria_lipo}%")
                    c2.metric("Limite de Voo", f"{d.limite_voo} m")
                    c3.metric("Alerta de Rede", " Ativo" if d.alerta_rede else " Normal")
                    st.write(f"**Posição GNSS:** {d.posicao_gnss}")
                    st.write(f"**Módulos:** {', '.join(_pj(d.modulos))}")
                    st.write(f"**Sensores:** {', '.join(_pj(d.sensores))}")
                    rotas = _pj(d.rotas_percorridas)
                    if rotas:
                        with st.expander(f" Rotas percorridas ({len(rotas)})"):
                            for r in rotas: st.write(f"→ {r}")

    with t_stats:
        df = _df("drones")
        if df.empty: st.info("Nenhum drone cadastrado.")
        else:
            st.subheader("Estatísticas da Frota")
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("Total", len(df))
            c2.metric("Ativos", int((df["status"]=="ativo").sum()))
            c3.metric("Bateria média", f"{df['bateria_lipo'].mean():.1f}%")
            c4.metric("Alertas ativos", int(df["alerta_rede"].sum()))
            fig = px.bar(df, x="id", y="bateria_lipo", color="bateria_lipo",
                         color_continuous_scale="RdYlGn", range_y=[0,100],
                         labels={"id":"Drone","bateria_lipo":"Bateria (%)"},
                         text_auto=True)
            fig.add_hline(y=20, line_dash="dash", line_color="red",
                          annotation_text="⚠ Nível crítico")
            fig.update_layout(showlegend=False, paper_bgcolor="rgba(0,0,0,0)",
                               plot_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)

    with t_upd:
        st.subheader("Atualizar Drone")
        df = _df("drones")
        if df.empty: st.info("Nenhum drone cadastrado."); return
        sel = st.selectbox("Selecione o drone", df["id"].tolist(), key="upd_drone")
        with Session() as s:
            d = s.query(Drone).filter_by(id=sel).first()
            if d:
                with st.form("f_drone_upd"):
                    c1,c2 = st.columns(2)
                    nb  = c1.slider("Bateria LiPo (%)", 0, 100, d.bateria_lipo)
                    nl  = c2.number_input("Limite de voo (m)", min_value=1, value=d.limite_voo)
                    np  = st.text_input("Posição GNSS", value=d.posicao_gnss)
                    na  = st.checkbox("Alerta de rede ativo", value=bool(d.alerta_rede))
                    nr  = st.text_input("Registrar nova rota (deixe vazio para não registrar)")
                    ns  = st.selectbox("Status",["ativo","aposentado"],
                                       index=0 if d.status=="ativo" else 1)
                    if st.form_submit_button(" Salvar", use_container_width=True):
                        d.bateria_lipo=nb; d.limite_voo=int(nl)
                        d.posicao_gnss=np; d.alerta_rede=na; d.status=ns
                        if nr.strip():
                            rotas=_pj(d.rotas_percorridas); rotas.append(nr.strip())
                            d.rotas_percorridas=_j(rotas)
                        s.commit(); st.success(" Drone atualizado!")

    with t_del:
        st.subheader("Remover / Aposentar Drone")
        df = _df("drones")
        if df.empty: st.info("Nenhum drone."); return
        sel = st.selectbox("Selecione o drone", df["id"].tolist(), key="del_drone")
        acao = st.radio("Ação", ["Aposentar (mantém histórico)","Remover permanentemente"])
        if st.button("Confirmar", type="primary"):
            with Session() as s:
                d = s.query(Drone).filter_by(id=sel).first()
                if "Aposentar" in acao:
                    d.status="aposentado"; s.commit()
                    st.success(f" Drone '{sel}' aposentado.")
                else:
                    s.delete(d); s.commit()
                    st.success(f" Drone '{sel}' removido permanentemente.")

# ═══════════════════════════════════════════════════════════════
#  PARQUES EÓLICOS
# ═══════════════════════════════════════════════════════════════
def page_parques():
    st.title(" Parques Eólicos")
    perfil = _perfil_atual()

    # Funcionário vê todas as abas EXCETO ➕ Cadastrar
    if perfil == "Gerente":
        abas = ["Cadastrar"," Listar & Dashboard",
                " Estatísticas"," Atualizar","Remover"]
        t_cad,t_list,t_stats,t_upd,t_del = st.tabs(abas)
    else:
        abas = [" Listar & Dashboard",
                " Estatísticas"," Atualizar"," Remover"]
        t_list,t_stats,t_upd,t_del = st.tabs(abas)

    if perfil == "Gerente":
        with t_cad:
            st.subheader("Cadastrar Novo Parque")
            with st.form("f_parq_cad"):
                c1,c2 = st.columns(2)
                pid   = c1.text_input("ID (ex: PARQ-001)").upper()
                nome  = c2.text_input("Nome do parque")
                op    = c1.text_input("Operadora")
                pais  = c2.text_input("País")
                estado= c1.text_input("Estado / Região")
                loc   = c2.text_input("Coordenadas (ex: -8.06, -34.87)")
                cap   = c1.number_input("Capacidade total (MW)", min_value=0.1, value=50.0)
                prod  = c2.number_input("Produção atual (MW)", min_value=0.0, value=30.0)
                vento = c1.number_input("Vento médio (km/h)", min_value=0.0, value=20.0)
                data  = c2.text_input("Data de inauguração (ex: 15/03/2019)")
                if st.form_submit_button(" Cadastrar", use_container_width=True):
                    if not pid or not nome: st.error("ID e nome obrigatórios.")
                    elif prod > cap: st.error("Produção não pode ser maior que a capacidade.")
                    else:
                        with Session() as s:
                            if s.query(Parque).filter_by(id=pid).first():
                                st.error(f"ID '{pid}' já existe.")
                            else:
                                efic = round((prod/cap)*100, 2)
                                s.add(Parque(id=pid,nome=nome,operadora=op,pais=pais,
                                             estado=estado,localizacao=loc,
                                             capacidade_total_mw=cap,producao_atual_mw=prod,
                                             eficiencia=efic,velocidade_vento_media=vento,
                                             data_inauguracao=data,status="ativo"))
                                s.commit()
                                st.success(f" Parque '{pid}' cadastrado! Eficiência: {efic}%")
        if perfil == "Funcionário":
            st.info(" Funcionários não têm permissão para cadastrar novos parques.")

    with t_list:
        st.subheader("Parques Cadastrados")
        df = _df("parques")
        if df.empty: st.info("Nenhum parque cadastrado.")
        else:
            st.dataframe(df[["id","nome","operadora","estado","pais",
                              "capacidade_total_mw","producao_atual_mw","eficiencia","status"]],
                         use_container_width=True, hide_index=True)
            st.markdown("---")
            st.subheader("Dashboard do Parque")
            sel = st.selectbox("Selecione o parque", df["id"].tolist())
            with Session() as s:
                p = s.query(Parque).filter_by(id=sel).first()
                if p:
                    c1,c2,c3,c4 = st.columns(4)
                    c1.metric("Capacidade", f"{p.capacidade_total_mw} MW")
                    c2.metric("Produção Atual", f"{p.producao_atual_mw} MW")
                    c3.metric("Eficiência", f"{p.eficiencia}%", _cls_ef(p.eficiencia))
                    c4.metric("Vento Médio", f"{p.velocidade_vento_media} km/h")
                    fig = go.Figure(go.Indicator(
                        mode="gauge+number+delta", value=p.eficiencia,
                        title={"text":"Aproveitamento (%)","font":{"color":"#cdd9e5"}},
                        gauge={"axis":{"range":[0,100]},"bar":{"color":"#00b4d8"},
                               "steps":[{"range":[0,40],"color":"#3d0c02"},
                                        {"range":[40,70],"color":"#3d2a00"},
                                        {"range":[70,100],"color":"#003d1a"}]},
                        delta={"reference":70,"relative":False}
                    ))
                    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                                      font_color="#cdd9e5", height=280,
                                      margin=dict(t=60,b=10))
                    st.plotly_chart(fig, use_container_width=True)

    with t_stats:
        df = _df("parques")
        if df.empty: st.info("Nenhum parque."); return
        st.subheader("Estatísticas Gerais")
        c1,c2,c3 = st.columns(3)
        c1.metric("Capacidade total", f"{df['capacidade_total_mw'].sum():.1f} MW")
        c2.metric("Produção total",   f"{df['producao_atual_mw'].sum():.1f} MW")
        c3.metric("Eficiência média", f"{df['eficiencia'].mean():.1f}%")
        c_a,c_b = st.columns(2)
        with c_a:
            fig = px.bar(df.sort_values("eficiencia",ascending=False),
                         x="id", y="eficiencia", color="eficiencia",
                         color_continuous_scale="Blues", range_y=[0,100],
                         text_auto=True,
                         labels={"id":"Parque","eficiencia":"Eficiência (%)"},
                         title="Ranking de Eficiência")
            fig.update_layout(showlegend=False, paper_bgcolor="rgba(0,0,0,0)",
                               plot_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)
        with c_b:
            fig = px.bar(df, x="id",
                         y=["producao_atual_mw","capacidade_total_mw"],
                         barmode="overlay", opacity=0.8,
                         labels={"id":"Parque","value":"MW","variable":""},
                         title="Produção vs Capacidade",
                         color_discrete_map={"producao_atual_mw":"#00b4d8",
                                              "capacidade_total_mw":"#1e3a52"})
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                               plot_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)

    with t_upd:
        st.subheader("Atualizar Parque")
        df = _df("parques")
        if df.empty: st.info("Nenhum parque."); return
        sel = st.selectbox("Selecione o parque", df["id"].tolist(), key="upd_parq")
        with Session() as s:
            p = s.query(Parque).filter_by(id=sel).first()
            if p:
                with st.form("f_parq_upd"):
                    c1,c2 = st.columns(2)
                    nn = c1.text_input("Nome",value=p.nome)
                    no = c2.text_input("Operadora",value=p.operadora)
                    nc = c1.number_input("Capacidade (MW)",min_value=0.1,value=float(p.capacidade_total_mw))
                    np = c2.number_input("Produção atual (MW)",min_value=0.0,value=float(p.producao_atual_mw))
                    nv = c1.number_input("Vento médio (km/h)",min_value=0.0,value=float(p.velocidade_vento_media))
                    ns = c2.selectbox("Status",["ativo","desativado"],
                                      index=0 if p.status=="ativo" else 1)
                    if st.form_submit_button(" Salvar", use_container_width=True):
                        p.nome=nn; p.operadora=no; p.velocidade_vento_media=nv; p.status=ns
                        p.capacidade_total_mw=nc; p.producao_atual_mw=np
                        p.eficiencia=round((np/nc)*100,2)
                        s.commit()
                        st.success(f" Parque atualizado! Nova eficiência: {p.eficiencia}%")

    with t_del:
        st.subheader("Remover / Desativar Parque")
        df = _df("parques")
        if df.empty: st.info("Nenhum parque."); return
        sel  = st.selectbox("Selecione o parque", df["id"].tolist(), key="del_parq")
        acao = st.radio("Ação", ["Desativar (mantém histórico)","Remover permanentemente"])
        if st.button("Confirmar", type="primary", key="btn_del_parq"):
            with Session() as s:
                p = s.query(Parque).filter_by(id=sel).first()
                if "Desativar" in acao:
                    p.status="desativado"; s.commit()
                    st.success(f" Parque '{sel}' desativado.")
                else:
                    s.delete(p); s.commit()
                    st.success(f" Parque '{sel}' removido.")


def page_turbinas():
    st.title(" Turbinas Eólicas")
    t_cad,t_list,t_stats,t_upd,t_del = st.tabs(
        ["Cadastrar"," Listar & Ficha"," Estatísticas"," Atualizar"," Inativar"])

    with t_cad:
        st.subheader("Cadastrar Nova Turbina")
        parques_ids = _df("parques")["id"].tolist() if not _df("parques").empty else []
        with st.form("f_turb_cad"):
            c1,c2 = st.columns(2)
            tid   = c1.text_input("ID da turbina (ex: TURB-001)").upper()
            pid   = c2.selectbox("Parque vinculado", parques_ids) if parques_ids else c2.text_input("ID do parque")
            modelo= c1.text_input("Modelo")
            fab   = c2.text_input("Fabricante")
            cap   = c1.number_input("Capacidade (MW)", min_value=0.1, value=2.5)
            alt   = c2.number_input("Altura da torre (m)", min_value=1.0, value=120.0)
            diam  = c1.number_input("Diâmetro do rotor (m)", min_value=1.0, value=150.0)
            hrs   = c2.number_input("Horas de operação acumuladas", min_value=0, value=0)
            loc   = c1.text_input("Localização exata (lat, lon)")
            data  = c2.text_input("Data de instalação (ex: 10/06/2021)")
            manut = c1.text_input("Data da última manutenção")
            if st.form_submit_button(" Cadastrar", use_container_width=True):
                if not tid or not modelo: st.error("ID e modelo obrigatórios.")
                else:
                    with Session() as s:
                        if s.query(Turbina).filter_by(id=tid).first():
                            st.error(f"ID '{tid}' já existe.")
                        else:
                            s.add(Turbina(id=tid,id_parque=pid,modelo=modelo,fabricante=fab,
                                          capacidade_mw=cap,altura_m=alt,diametro_rotor_m=diam,
                                          localizacao_exata=loc,status="operacional",
                                          data_instalacao=data,horas_operacao=int(hrs),
                                          ultima_manutencao=manut,historico_incidentes=_j([])))
                            s.commit(); st.success(f" Turbina '{tid}' cadastrada!")

    with t_list:
        df = _df("turbinas")
        if df.empty: st.info("Nenhuma turbina cadastrada.")
        else:
            st.dataframe(df[["id","id_parque","modelo","fabricante",
                              "capacidade_mw","status","horas_operacao"]],
                         use_container_width=True, hide_index=True)
            st.markdown("---")
            st.subheader("Ficha Técnica")
            sel = st.selectbox("Selecione a turbina", df["id"].tolist(), key="sel_turb_ficha")
            with Session() as s:
                t = s.query(Turbina).filter_by(id=sel).first()
                if t:
                    c1,c2,c3,c4 = st.columns(4)
                    c1.metric("Capacidade",f"{t.capacidade_mw} MW")
                    c2.metric("Altura",f"{t.altura_m} m")
                    c3.metric("Diâm. Rotor",f"{t.diametro_rotor_m} m")
                    c4.metric("Horas Op.",f"{t.horas_operacao} h")
                    st.write(f"**Parque:** {t.id_parque}  |  **Status:** {t.status.upper()}")
                    st.write(f"**Localização:** {t.localizacao_exata}")
                    st.write(f"**Instalação:** {t.data_instalacao}  |  **Últ. Manutenção:** {t.ultima_manutencao}")
                    inc = _pj(t.historico_incidentes)
                    if inc:
                        with st.expander(f" Incidentes registrados ({len(inc)})"):
                            for i in inc: st.write(f"• {i}")
                    with st.expander("Registrar novo incidente"):
                        data_inc = st.text_input("Data do incidente")
                        desc_inc = st.text_input("Descrição")
                        sev_inc  = st.selectbox("Severidade",["Baixa","Média","Alta"])
                        if st.button("Registrar incidente"):
                            inc.append(f"[{data_inc}][{sev_inc}] {desc_inc}")
                            t.historico_incidentes = _j(inc)
                            s.commit(); st.success(" Incidente registrado!")

    with t_stats:
        df = _df("turbinas")
        if df.empty: st.info("Nenhuma turbina."); return
        c1,c2,c3 = st.columns(3)
        c1.metric("Total", len(df))
        c2.metric("Horas méd.", f"{df['horas_operacao'].mean():.0f} h")
        c3.metric("Cap. total", f"{df['capacidade_mw'].sum():.1f} MW")
        c_a, c_b = st.columns(2)
        with c_a:
            cts = df["status"].value_counts().reset_index()
            cts.columns = ["Status","Qtd"]
            fig = px.pie(cts, names="Status", values="Qtd",
                         title="Distribuição por Status",
                         color_discrete_sequence=["#00b4d8","#f4a261","#e63946"])
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)
        with c_b:
            fig = px.bar(df.sort_values("horas_operacao",ascending=False),
                         x="id", y="horas_operacao",
                         color="id_parque",
                         labels={"id":"Turbina","horas_operacao":"Horas de operação"},
                         title="Horas de Operação por Turbina",
                         text_auto=True)
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                               plot_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)

    with t_upd:
        df = _df("turbinas")
        if df.empty: st.info("Nenhuma turbina."); return
        sel = st.selectbox("Selecione a turbina", df["id"].tolist(), key="upd_turb")
        with Session() as s:
            t = s.query(Turbina).filter_by(id=sel).first()
            if t:
                with st.form("f_turb_upd"):
                    c1,c2 = st.columns(2)
                    nm = c1.text_input("Modelo",value=t.modelo)
                    nf = c2.text_input("Fabricante",value=t.fabricante)
                    nh = c1.number_input("Horas de operação",min_value=0,value=t.horas_operacao)
                    nd = c2.text_input("Data últ. manutenção",value=t.ultima_manutencao or "")
                    ns = c1.selectbox("Status",["operacional","manutencao","inativa"],
                                      index=["operacional","manutencao","inativa"].index(t.status) if t.status in ["operacional","manutencao","inativa"] else 0)
                    if st.form_submit_button(" Salvar", use_container_width=True):
                        t.modelo=nm; t.fabricante=nf; t.horas_operacao=int(nh)
                        t.ultima_manutencao=nd; t.status=ns
                        s.commit(); st.success(" Turbina atualizada!")

    with t_del:
        df = _df("turbinas")
        if df.empty: st.info("Nenhuma turbina."); return
        sel  = st.selectbox("Selecione a turbina", df["id"].tolist(), key="del_turb")
        acao = st.radio("Ação", ["Inativar (mantém histórico)","Remover permanentemente"])
        if st.button("Confirmar", type="primary", key="btn_del_turb"):
            with Session() as s:
                t = s.query(Turbina).filter_by(id=sel).first()
                if "Inativar" in acao:
                    t.status="inativa"; s.commit()
                    st.success(f" Turbina '{sel}' inativada.")
                else:
                    s.delete(t); s.commit()
                    st.success(f" Turbina '{sel}' removida.")

# ══════════════════════════════════════════════════════════════
#  OCORRÊNCIAS
# ══════════════════════════════════════════════════════════════
def page_ocorrencias():
    st.title(" Ocorrências de Dispersão")
    t_cad,t_list,t_stats,t_upd,t_del = st.tabs(
        [" Registrar"," Listar & Detalhes"," Estatísticas"," Atualizar"," Excluir"])

    with t_cad:
        st.subheader("Registrar Nova Ocorrência")
        turb_ids = _df("turbinas")["id"].tolist()
        with st.form("f_oc_cad"):
            c1,c2 = st.columns(2)
            oid   = c1.text_input("ID (ex: OC-001)").upper()
            tid   = c2.selectbox("Turbina afetada", turb_ids) if turb_ids else c2.text_input("ID turbina")
            data  = c1.text_input("Data (ex: 03/06/2026)")
            hora  = c2.text_input("Horário (ex: 14:35)")
            ave   = c1.text_input("Tipo de ave detectada")
            qtd   = c2.number_input("Quantidade de aves", min_value=1, value=10)
            metodo= st.selectbox("Método de dispersão",
                                 ["Sonoro (bioacústico)","Luminoso",
                                  "Drones de afugentamento","Combinado"])
            efic  = st.slider("Eficácia da dispersão (%)", 0, 100, 70)
            ia    = st.checkbox("Detectado pelo sistema de IA")
            conf  = st.slider("Confiança da IA (%)", 0, 100, 90) if ia else 0
            if st.form_submit_button(" Registrar", use_container_width=True):
                if not oid or not ave: st.error("ID e tipo de ave obrigatórios.")
                else:
                    resultado     = "disperso" if efic>=75 else "parcial" if efic>=40 else "falso_positivo"
                    classificacao = "critico" if qtd>=50 else "monitoramento" if qtd>=20 else "normal"
                    with Session() as s:
                        if s.query(Ocorrencia).filter_by(id=oid).first():
                            st.error(f"ID '{oid}' já existe.")
                        else:
                            s.add(Ocorrencia(id=oid,data=data,horario=hora,id_turbina=tid,
                                              tipo_ave=ave,quantidade_aves=int(qtd),
                                              metodo_dispersao=metodo,eficacia=efic,
                                              detectado_ia=ia,confianca_ia=conf,
                                              resultado=resultado,classificacao=classificacao,
                                              notas_tecnicas=_j([]),status="valido"))
                            s.commit()
                            st.success(f" Ocorrência '{oid}' registrada!")
                            c1_r, c2_r = st.columns(2)
                            c1_r.metric("Resultado automático", resultado.upper())
                            c2_r.metric("Criticidade automática", classificacao.upper())

    with t_list:
        df = _df("ocorrencias")
        if df.empty: st.info("Nenhuma ocorrência registrada.")
        else:
            cores = {"disperso":"","parcial":"","falso_positivo":""}
            df["resultado_icon"] = df["resultado"].map(lambda x: f"{cores.get(x,'')} {x}")
            st.dataframe(df[["id","data","horario","id_turbina","tipo_ave",
                              "quantidade_aves","eficacia","resultado_icon","classificacao","status"]],
                         use_container_width=True, hide_index=True)
            st.markdown("---")
            sel = st.selectbox("Ver detalhes de:", df["id"].tolist())
            with Session() as s:
                o = s.query(Ocorrencia).filter_by(id=sel).first()
                if o:
                    c1,c2,c3,c4 = st.columns(4)
                    c1.metric("Eficácia", f"{o.eficacia}%")
                    c2.metric("Resultado", o.resultado.upper())
                    c3.metric("Criticidade", o.classificacao.upper())
                    c4.metric("Origem", " IA" if o.detectado_ia else " Manual")
                    if o.detectado_ia:
                        st.write(f"**Confiança da IA:** {o.confianca_ia}%")
                    notas = _pj(o.notas_tecnicas)
                    if notas:
                        with st.expander(f" Notas técnicas ({len(notas)})"):
                            for n in notas: st.write(f"• {n}")
                    with st.expander(" Adicionar nota técnica"):
                        data_n = st.text_input("Data da nota")
                        autor  = st.text_input("Autor")
                        texto  = st.text_area("Nota")
                        if st.button("Adicionar nota"):
                            notas.append(f"[{data_n}][{autor}] {texto}")
                            o.notas_tecnicas = _j(notas); s.commit()
                            st.success(" Nota adicionada!")

    with t_stats:
        df = _df("ocorrencias")
        if df.empty: st.info("Nenhuma ocorrência."); return

        validas = df[df["status"]=="valido"]
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Total", len(df))
        c2.metric("Válidas", len(validas))
        c3.metric("Eficácia média", f"{validas['eficacia'].mean():.1f}%" if not validas.empty else "—")
        c4.metric("Detectadas pela IA", int(df["detectado_ia"].sum()))

        c_a, c_b = st.columns(2)
        with c_a:
            grp = df.groupby("tipo_ave")["eficacia"].mean().round(1).reset_index()
            fig = px.bar(grp.sort_values("eficacia",ascending=False),
                         x="tipo_ave", y="eficacia", text_auto=True,
                         color="eficacia", color_continuous_scale="Greens",
                         range_y=[0,100], title="Eficácia Média por Espécie",
                         labels={"tipo_ave":"Ave","eficacia":"Eficácia (%)"})
            fig.update_layout(showlegend=False, paper_bgcolor="rgba(0,0,0,0)",
                               plot_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)
        with c_b:
            cts = df["resultado"].value_counts().reset_index()
            cts.columns=["Resultado","Qtd"]
            fig = px.pie(cts, names="Resultado", values="Qtd",
                         title="Distribuição de Resultados",
                         color_discrete_sequence=["#2ecc71","#f39c12","#e74c3c"])
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)

        grp2 = df.groupby("metodo_dispersao")["eficacia"].mean().round(1).reset_index()
        fig2 = px.bar(grp2.sort_values("eficacia",ascending=False),
                      x="metodo_dispersao", y="eficacia", text_auto=True,
                      color="eficacia", color_continuous_scale="Blues",
                      range_y=[0,100], title="Eficácia Média por Método de Dispersão",
                      labels={"metodo_dispersao":"Método","eficacia":"Eficácia (%)"})
        fig2.update_layout(showlegend=False, paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
        st.plotly_chart(fig2, use_container_width=True)

    with t_upd:
        df = _df("ocorrencias")
        if df.empty: st.info("Nenhuma ocorrência."); return
        sel = st.selectbox("Selecione a ocorrência", df["id"].tolist(), key="upd_oc")
        with Session() as s:
            o = s.query(Ocorrencia).filter_by(id=sel).first()
            if o:
                with st.form("f_oc_upd"):
                    nc = st.selectbox("Classificação",
                                      ["normal","monitoramento","critico"],
                                      index=["normal","monitoramento","critico"].index(o.classificacao)
                                      if o.classificacao in ["normal","monitoramento","critico"] else 0)
                    ns = st.selectbox("Status",["valido","invalido","duplicado"],
                                      index=["valido","invalido","duplicado"].index(o.status)
                                      if o.status in ["valido","invalido","duplicado"] else 0)
                    fp = st.checkbox("Marcar como falso-positivo")
                    just = st.text_input("Justificativa (obrigatória se falso-positivo)")
                    if st.form_submit_button(" Salvar", use_container_width=True):
                        o.classificacao = nc; o.status = ns
                        if fp:
                            o.resultado="falso_positivo"; o.status="invalido"
                            notas=_pj(o.notas_tecnicas)
                            notas.append(f"[CORREÇÃO] Falso-positivo: {just}")
                            o.notas_tecnicas=_j(notas)
                        s.commit(); st.success(" Ocorrência atualizada!")

    with t_del:
        st.subheader("Excluir Ocorrência  (restrito à supervisão)")
        df = _df("ocorrencias")
        if df.empty: st.info("Nenhuma ocorrência."); return
        sel   = st.selectbox("Selecione a ocorrência", df["id"].tolist(), key="del_oc")
        senha = st.text_input("Senha do supervisor", type="password")
        motivo= st.selectbox("Motivo", ["invalido","duplicado"])
        if st.button("Excluir com supervisão", type="primary"):
            if senha != "supervisor123": st.error("Senha de supervisor incorreta.")
            else:
                with Session() as s:
                    o = s.query(Ocorrencia).filter_by(id=sel).first()
                    s.delete(o); s.commit()
                    st.success(f"Ocorrência '{sel}' excluída ({motivo}).")

# ═══════════════════════════════════════════════════════════════
#  RELATÓRIOS
# ═══════════════════════════════════════════════════════════════
def page_relatorios():
    st.title(" Relatórios e Dashboards")
    perfil = _perfil_atual()

    # ── Conteúdo das abas de leitura (compartilhado entre perfis) ─
    def render_painel(chave=""):
        df = _df("relatorios")
        if df.empty: st.info("Nenhum relatório cadastrado."); return
        st.dataframe(df[["id","nome","tipo","id_parque","periodo_inicio",
                          "periodo_fim","economia_estimada","eficacia_media","status"]],
                     use_container_width=True, hide_index=True)
        st.markdown("---")
        sel = st.selectbox("Painel do relatório:", df["id"].tolist(), key=f"sel_rel_{chave}")
        with Session() as s:
            r = s.query(Relatorio).filter_by(id=sel).first()
            if r:
                ec_anual = round(r.economia_estimada * 12, 2)
                c1,c2,c3,c4 = st.columns(4)
                c1.metric("kWh preservados", f"{r.kwh_preservados:,.0f}")
                c2.metric("Economia no período", f"R$ {r.economia_estimada:,.2f}")
                c3.metric("Projeção anual", f"R$ {ec_anual:,.2f}")
                c4.metric("Performance", _cls_ef(r.eficacia_media))
                fig = go.Figure(go.Indicator(
                    mode="gauge+number", value=r.eficacia_media,
                    title={"text":"Eficácia Média (%)","font":{"color":"#cdd9e5"}},
                    gauge={"axis":{"range":[0,100]},"bar":{"color":"#9b59b6"},
                           "steps":[{"range":[0,40],"color":"#3d0c02"},
                                    {"range":[40,70],"color":"#3d2a00"},
                                    {"range":[70,100],"color":"#003d1a"}]}
                ))
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                                  font_color="#cdd9e5", height=260,
                                  margin=dict(t=60,b=10))
                st.plotly_chart(fig, use_container_width=True)
                moms = _pj(r.momentos_maior_ativacao)
                fils = _pj(r.filtros)
                if moms:
                    with st.expander(f" Momentos de maior ativação ({len(moms)})"):
                        for m in moms: st.write(f"• {m}")
                if fils:
                    with st.expander(f" Filtros aplicados ({len(fils)})"):
                        for f in fils: st.write(f"▶ {f}")

    def render_financeiro():
        df = _df("relatorios")
        if df.empty: st.info("Nenhum relatório."); return
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("Relatórios ativos", int((df["status"]=="ativo").sum()))
        c2.metric("Economia total", f"R$ {df['economia_estimada'].sum():,.2f}")
        c3.metric("kWh total", f"{df['kwh_preservados'].sum():,.0f}")
        c4.metric("Eficácia média", f"{df['eficacia_media'].mean():.1f}%")
        c_a,c_b = st.columns(2)
        with c_a:
            grp = df.groupby("id_parque")["economia_estimada"].sum().reset_index()
            fig = px.bar(grp, x="id_parque", y="economia_estimada", text_auto=True,
                         color="economia_estimada", color_continuous_scale="Purples",
                         title="Economia por Parque (R$)",
                         labels={"id_parque":"Parque","economia_estimada":"R$"})
            fig.update_layout(showlegend=False, paper_bgcolor="rgba(0,0,0,0)",
                               plot_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig, use_container_width=True)
        with c_b:
            grp2 = df.groupby("tipo")["economia_estimada"].sum().reset_index()
            fig2 = px.pie(grp2, names="tipo", values="economia_estimada",
                          title="Economia por Tipo de Relatório",
                          color_discrete_sequence=["#9b59b6","#3498db"])
            fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#cdd9e5")
            st.plotly_chart(fig2, use_container_width=True)
        st.subheader("Comparar dois relatórios")
        ids = df["id"].tolist()
        if len(ids) >= 2:
            c_x,c_y = st.columns(2)
            r1 = c_x.selectbox("Relatório A", ids, key="cmp_a")
            r2 = c_y.selectbox("Relatório B", ids, index=1, key="cmp_b")
            if r1 != r2:
                sub = df[df["id"].isin([r1,r2])][["id","tipo","eficacia_media",
                    "downtime_evitado_h","kwh_preservados","economia_estimada"]].set_index("id")
                st.dataframe(sub.T, use_container_width=True)

    # ══ CLIENTE: apenas visualização ═════════════════════════════
    if perfil == "Cliente":
        t_list, t_fin = st.tabs([" Painel"," Visão Financeira"])
        with t_list: render_painel("cli")
        with t_fin:  render_financeiro()
        return

    # ══ FUNCIONÁRIO / GERENTE: acesso completo ════════════════════
    t_cad,t_list,t_fin,t_upd,t_del = st.tabs(
        [" Criar"," Painel"," Visão Financeira"," Atualizar"," Excluir"])

    with t_cad:
        st.subheader("Criar Novo Relatório / Dashboard")
        parq_ids = _df("parques")["id"].tolist()
        with st.form("f_rel_cad"):
            c1,c2 = st.columns(2)
            rid   = c1.text_input("ID (ex: REL-001)").upper()
            nome  = c2.text_input("Nome do relatório")
            tipo  = c1.selectbox("Tipo",["financeiro","preditivo"])
            pid   = c2.selectbox("Parque", parq_ids) if parq_ids else c2.text_input("ID parque")
            per_i = c1.text_input("Período inicial (ex: 01/01/2026)")
            per_f = c2.text_input("Período final   (ex: 31/03/2026)")
            cap   = c1.number_input("Capacidade do parque (MW)", min_value=0.1, value=50.0)
            custo = c2.number_input("Custo do kWh (R$)", min_value=0.001, value=0.75, format="%.4f")
            dt    = c1.number_input("Horas de downtime evitadas", min_value=0.0, value=100.0)
            num_oc= c2.number_input("Nº de ocorrências no período", min_value=0, value=30)
            ef    = st.slider("Eficácia média das dispersões (%)", 0, 100, 75)
            momentos_txt = st.text_area("Momentos de maior ativação (1 por linha)")
            filtros_txt  = st.text_area("Filtros aplicados (1 por linha)")
            data_c = c1.text_input("Data de criação (ex: 03/06/2026)")
            if st.form_submit_button(" Criar Relatório", use_container_width=True):
                if not rid or not nome: st.error("ID e nome obrigatórios.")
                else:
                    kwh = dt * cap * 1000; ec = round(kwh * custo, 2)
                    moms = [m for m in momentos_txt.strip().split("\n") if m.strip()]
                    fils = [f for f in filtros_txt.strip().split("\n") if f.strip()]
                    with Session() as s:
                        if s.query(Relatorio).filter_by(id=rid).first():
                            st.error(f"ID '{rid}' já existe.")
                        else:
                            s.add(Relatorio(id=rid,nome=nome,tipo=tipo,id_parque=pid,
                                             periodo_inicio=per_i,periodo_fim=per_f,
                                             custo_kwh=custo,capacidade_parque_mw=cap,
                                             downtime_evitado_h=dt,kwh_preservados=round(kwh,2),
                                             economia_estimada=ec,num_ocorrencias=int(num_oc),
                                             eficacia_media=ef,momentos_maior_ativacao=_j(moms),
                                             filtros=_j(fils),data_criacao=data_c,status="ativo"))
                            s.commit()
                            st.success(f" Relatório '{rid}' criado!")
                            c1m,c2m = st.columns(2)
                            c1m.metric("kWh preservados",f"{kwh:,.0f} kWh")
                            c2m.metric("Economia estimada",f"R$ {ec:,.2f}")

    with t_list: render_painel("full")
    with t_fin:  render_financeiro()

    with t_upd:
        df = _df("relatorios")
        if df.empty: st.info("Nenhum relatório."); return
        sel = st.selectbox("Selecione o relatório", df["id"].tolist(), key="upd_rel")
        with Session() as s:
            r = s.query(Relatorio).filter_by(id=sel).first()
            if r:
                with st.form("f_rel_upd"):
                    c1,c2 = st.columns(2)
                    nn  = c1.text_input("Nome",value=r.nome)
                    nd  = c2.number_input("Downtime evitado (h)",min_value=0.0,value=float(r.downtime_evitado_h))
                    nc  = c1.number_input("Custo kWh (R$)",min_value=0.001,value=float(r.custo_kwh),format="%.4f")
                    nef = c2.slider("Eficácia média (%)",0,100,int(r.eficacia_media))
                    ns  = c1.selectbox("Status",["ativo","arquivado"],
                                       index=0 if r.status=="ativo" else 1)
                    if st.form_submit_button(" Salvar e recalcular", use_container_width=True):
                        r.nome=nn; r.eficacia_media=nef; r.status=ns
                        r.custo_kwh=nc; r.downtime_evitado_h=nd
                        kwh = nd * r.capacidade_parque_mw * 1000
                        r.kwh_preservados=round(kwh,2); r.economia_estimada=round(kwh*nc,2)
                        s.commit()
                        st.success(f" Atualizado! Nova economia: R$ {r.economia_estimada:,.2f}")

    with t_del:
        df = _df("relatorios")
        if df.empty: st.info("Nenhum relatório."); return
        sel  = st.selectbox("Selecione o relatório", df["id"].tolist(), key="del_rel")
        acao = st.radio("Ação", ["Arquivar (mantém histórico)","Excluir permanentemente"])
        if st.button("Confirmar", type="primary", key="btn_del_rel"):
            with Session() as s:
                r = s.query(Relatorio).filter_by(id=sel).first()
                if "Arquivar" in acao:
                    r.status="arquivado"; s.commit()
                    st.success(f"Relatório '{sel}' arquivado.")
                else:
                    s.delete(r); s.commit()
                    st.success(f"Relatório '{sel}' excluído.")


# ═══════════════════════════════════════════════════════════════
#  ROTEAMENTO PRINCIPAL
# ═══════════════════════════════════════════════════════════════
if   "Dashboard"  in pagina: page_dashboard()
elif "Usuários"   in pagina: page_usuarios()
elif "Drones"     in pagina: page_drones()
elif "Parques"    in pagina: page_parques()
elif "Turbinas"   in pagina: page_turbinas()
elif "Ocorrências"in pagina: page_ocorrencias()
elif "Relatórios" in pagina: page_relatorios()
