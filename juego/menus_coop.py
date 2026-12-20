"""Menús de las salas cooperativas y del tablón de encargos entre jugadores (En línea).

Lo arbitra servidor/coop.py y el estado llega por coop_cliente.py. El menú se refresca solo cuando cambia el estado que
manda el servidor, así que las salas, los «listo» y los encargos se ven al momento sin cerrar y volver a abrir.
"""
from .i18n import tr
from .menus import EntradaTexto, Menu, Opcion

ACTIVIDADES = (("general", "General"), ("expedicion", "Expedición"), ("caceria", "Cacería"), ("atraco", "Atraco"))


class MenuCoop(Menu):
    """Menú que pide el tablero cada pocos segundos y se redibuja cuando llega un estado distinto."""

    def __init__(self, app, p, titulo, fuente, **mas):
        self._p = p
        self._cli = p.sis.coop_cliente
        self._visto = None
        self._t_pedir = 2.0
        super().__init__(app, titulo, fuente, **mas)

    def actualizar(self, dt):
        super().actualizar(dt)
        est = self._cli.estado()
        visto = repr(est)
        if visto != self._visto:
            self._visto = visto
            self.refrescar(False)
        self._t_pedir -= dt
        if self._t_pedir <= 0:
            self._t_pedir = 2.0
            self._cli.enviar("tablero")


def _pedir_numero(app, p, titulo, hecho, tope=50000, ayuda=None):
    def f(t):
        texto = str(t).strip().replace(".", "").replace(",", "")
        if not texto.isdigit():
            app.son("error")
            app.decir(tr("Escribe un número entero, sin letras ni signos."), True)
            return
        n = int(texto)
        if n < 0 or n > tope:
            app.son("error")
            app.decir(tr("El número tiene que estar entre 0 y {tope}.").format(tope=tope), True)
            return
        hecho(n)
    app.abrir(EntradaTexto(app, titulo, f, maximo=12, ayuda=ayuda))


def _actividad_txt(clave):
    for k, nombre in ACTIVIDADES:
        if k == clave:
            return tr(nombre)
    return str(clave)


def abrir(p):
    if not getattr(p, "en_servidor", False) or getattr(p, "red", None) is None:
        app = getattr(p, "app", None)
        if app is not None:
            app.son("error")
            app.decir(tr("Las salas cooperativas son de los servidores en línea: aquí no hay a quién unirse."), True)
        return
    app = p.app
    cli = p.sis.coop_cliente
    cli.enviar("tablero")

    def avisar(texto):
        app.son("menu_ok")
        app.decir(texto, True)

    def crear_sala(actividad):
        def con_tope(n):
            if cli.enviar("crear", actividad=actividad, max=n):
                avisar(tr("Pides crear una sala cooperativa de {n} plazas.").format(n=n))
        ops = [Opcion(tr("Dos plazas"), lambda: con_tope(2), ayuda=tr("Sala para dos jugadores.")),
               Opcion(tr("Tres plazas"), lambda: con_tope(3), ayuda=tr("Sala para tres jugadores.")),
               Opcion(tr("Cuatro plazas"), lambda: con_tope(4), ayuda=tr("Sala para cuatro jugadores, el máximo."))]
        app.abrir(Menu(app, tr("¿Cuántos jugadores como máximo?"), ops))

    def elegir_actividad():
        ops = [Opcion(tr(nombre), (lambda k=k: crear_sala(k)),
                      ayuda=tr("La sala queda etiquetada con esta actividad; los jugadores que se unan la verán en el tablero."))
               for k, nombre in ACTIVIDADES]
        app.abrir(Menu(app, tr("¿Para qué es la sala?"), ops))

    def publicar_encargo():
        def con_texto(t):
            descripcion = str(t).strip()[:160]
            if not descripcion:
                return
            def con_recompensa(n):
                if n < 1:
                    app.son("error")
                    app.decir(tr("La recompensa tiene que ser de al menos 1 euro."), True)
                    return
                if cli.enviar("publicar", descripcion=descripcion, recompensa=n):
                    avisar(tr("Encargo enviado al tablón: {n} euros en depósito.").format(n=n))
            _pedir_numero(app, p, tr("¿Cuánto pagas de recompensa? Sale de tu dinero al publicar"), con_recompensa,
                          tope=50000, ayuda=tr("La recompensa queda depositada y se le paga a quien complete el encargo. Si no lo completa nadie, el dinero sigue en depósito."))
        app.abrir(EntradaTexto(app, tr("¿Qué hay que hacer? Cuéntalo en pocas palabras"), con_texto, maximo=160,
                               ayuda=tr("Por ejemplo: «traer 3 cajas de munición al muelle» o «cubrirme mientras abro la caja».")))

    def confirmar_entrega(e):
        def hecho():
            if cli.enviar("completar", encargo=e.get("id")):
                avisar(tr("Avisas de que el encargo está hecho."))
        ops = [Opcion(tr("Sí, ya está hecho: cobrar {n} euros").format(n=e.get("recompensa", 0)), hecho,
                      ayuda=tr("El servidor te paga la recompensa depositada y cierra el encargo.")),
               Opcion(tr("Todavía no"), ayuda=tr("Vuelve al tablero sin tocar el encargo."))]
        app.abrir(Menu(app, tr("¿Dar por completado el encargo?") + " " + str(e.get("descripcion", "")), ops))

    def aceptar_encargo(e):
        if cli.enviar("aceptar", encargo=e.get("id")):
            avisar(tr("Aceptas el encargo: {desc}").format(desc=str(e.get("descripcion", ""))))

    def unirse(sala):
        if cli.enviar("unir", sala=sala.get("id")):
            avisar(tr("Pides entrar en la sala {sid}.").format(sid=sala.get("id", "")))

    def fijar_estado():
        def con_clave(clave):
            clave = str(clave).strip()[:40]
            if not clave:
                return
            def con_valor(valor):
                valor = str(valor).strip()[:200]
                if cli.enviar("mover", clave=clave, valor=valor):
                    avisar(tr("Apuntas «{clave}: {valor}» en el estado compartido.").format(clave=clave, valor=valor))
            app.abrir(EntradaTexto(app, tr("¿Qué valor tiene «{clave}»?").format(clave=clave), con_valor, maximo=200))
        app.abrir(EntradaTexto(app, tr("¿Qué dato quieres compartir con la sala? (nombre corto)"), con_clave, maximo=40,
                               ayuda=tr("Por ejemplo: «camara», «codigo», «turno». Todos los de la sala lo verán en el estado compartido.")))

    def repartir():
        def con_total(n):
            if n < 1:
                app.son("error")
                app.decir(tr("Escribe una cantidad mayor que cero."), True)
                return
            if cli.enviar("repartir", total=n):
                avisar(tr("Pides repartir {n} euros entre los miembros.").format(n=n))
        _pedir_numero(app, p, tr("¿Cuántos euros de botín se reparten entre los de la sala?"), con_total,
                      tope=1000000, ayuda=tr("Es un reparto para llevar la cuenta entre la sala: el dinero se lo queda cada uno y aquí se calcula cuánto toca a cada miembro."))

    def salir_sala():
        if cli.enviar("salir"):
            avisar(tr("Sales de la sala cooperativa."))

    def ver_estado(sala):
        est = sala.get("estado") or {}
        ops = [Opcion(tr("{clave}: {valor}").format(clave=k, valor=v), ayuda=tr("Un dato compartido por la sala."))
               for k, v in est.items()] or [Opcion(tr("Todavía no hay datos compartidos"), ayuda=tr("Cualquiera de la sala puede apuntar un dato desde el menú de la sala."))]
        app.abrir(Menu(app, tr("Estado compartido de la sala"), ops))

    def fuente():
        est = cli.estado()
        yo = cli.mi_nombre()
        salas = est.get("salas") or []
        encargos = est.get("encargos") or []
        sid = est.get("mi_sala") or ""
        sala = next((s for s in salas if isinstance(s, dict) and s.get("id") == sid), None) if sid else None
        out = []
        if sala:
            miembros = sala.get("miembros") or []
            listos = sum(1 for q in miembros if isinstance(q, dict) and q.get("listo"))
            mio = next((q for q in miembros if isinstance(q, dict) and q.get("nombre") == yo), None)
            out.append(Opcion(tr("Sala {sid}: {actividad}, {n}/{max} jugadores, {listos} listos").format(
                sid=sala.get("id", ""), actividad=_actividad_txt(sala.get("actividad", "general")),
                n=len(miembros), max=sala.get("max", 4), listos=listos),
                ayuda=tr("El líder es {lider}. Cuando todos estén listos, el líder puede repartir el botín o mover a la sala.").format(lider=sala.get("lider", ""))))
            for q in miembros:
                if isinstance(q, dict):
                    out.append(Opcion(tr("{nombre}: {estado}").format(nombre=q.get("nombre", ""),
                                                                      estado=tr("listo") if q.get("listo") else tr("aún no está listo")),
                                      ayuda=tr("Un miembro de tu sala cooperativa.")))
            listo = bool(mio and mio.get("listo"))
            out.append(Opcion(tr("Quitar mi «listo»") if listo else tr("Estar listo"),
                              lambda listo=listo: cli.enviar("listo", listo=not listo),
                              ayuda=tr("Marca que estás preparado para empezar la actividad. Se puede quitar en cualquier momento.")))
            out.append(Opcion(tr("Anotar un dato compartido"), fijar_estado,
                              ayuda=tr("Apunta un nombre corto y su valor para que lo vean los demás de la sala.")))
            out.append(Opcion(tr("Ver el estado compartido"), (lambda s=sala: ver_estado(s)),
                              ayuda=tr("Lo que ha apuntado la sala: por ejemplo, la cámara a la que vais o el código de la puerta.")))
            out.append(Opcion(tr("Repartir un botín"), repartir,
                              ayuda=tr("Calcula cuánto toca a cada miembro. El que menos no pierde: el resto cae en el primero de la lista.")))
            out.append(Opcion(tr("Salir de la sala"), salir_sala,
                              ayuda=tr("Dejas la sala. Si eras el líder, el mando pasa a otro miembro; si estabas solo, la sala se cierra.")))
        else:
            out.append(Opcion(tr("Crear una sala cooperativa"), elegir_actividad,
                              ayuda=tr("Te da un código de sala para que entren tus amigos. Caben de dos a cuatro jugadores.")))
            abiertas = [s for s in salas if isinstance(s, dict) and s.get("activa", True) and s.get("id")]
            for s in abiertas:
                miembros = s.get("miembros") or []
                out.append(Opcion(tr("Unirme a {sid}: {actividad} ({n}/{max})").format(
                    sid=s.get("id", ""), actividad=_actividad_txt(s.get("actividad", "general")),
                    n=len(miembros), max=s.get("max", 4)),
                    (lambda ss=s: unirse(ss)),
                    ayuda=tr("Líder: {lider}. Entras con tu nombre de este servidor.").format(lider=s.get("lider", ""))))
            if not abiertas:
                out.append(Opcion(tr("No hay salas cooperativas abiertas"), ayuda=tr("Crea la tuya y da su código a tus amigos para que entren.")))
        out.append(Opcion(tr("Publicar un encargo en el tablón"), publicar_encargo,
                          ayuda=tr("Ofreces una recompensa por algo que otro jugador haga. El dinero queda depositado y se cobra al completarlo.")))
        libres = [e for e in encargos if isinstance(e, dict) and not e.get("completado") and not e.get("aceptado_por") and e.get("autor") != yo]
        for e in libres:
            out.append(Opcion(tr("Aceptar encargo de {autor}: {desc} (+{n} euros)").format(
                autor=e.get("autor", ""), desc=e.get("descripcion", ""), n=e.get("recompensa", 0)),
                (lambda ee=e: aceptar_encargo(ee)),
                ayuda=tr("Te comprometes a hacerlo. Solo lo puedes aceptar uno; cuando lo termines, cobra la recompensa.")))
        if not libres:
            out.append(Opcion(tr("No hay encargos libres ahora mismo"), ayuda=tr("Publica uno tuyo o mira si alguno de los que aceptaste está listo para cobrarse.")))
        mios = [e for e in encargos if isinstance(e, dict) and e.get("aceptado_por") == yo and not e.get("completado")]
        for e in mios:
            out.append(Opcion(tr("Entregar encargo: {desc} (+{n} euros)").format(desc=e.get("descripcion", ""), n=e.get("recompensa", 0)),
                              (lambda ee=e: confirmar_entrega(ee)),
                              ayuda=tr("Lo marcas como hecho y el servidor te paga la recompensa. Solo se puede cobrar una vez.")))
        publicados = [e for e in encargos if isinstance(e, dict) and e.get("autor") == yo]
        for e in publicados:
            if e.get("completado"):
                estado = tr("completado")
            elif e.get("aceptado_por"):
                estado = tr("lo está haciendo {nombre}").format(nombre=e.get("aceptado_por", ""))
            else:
                estado = tr("abierto, esperando a alguien")
            out.append(Opcion(tr("Tu encargo «{desc}»: {estado} ({n} euros)").format(
                desc=e.get("descripcion", ""), estado=estado, n=e.get("recompensa", 0)),
                ayuda=tr("Un encargo que publicaste. La recompensa quedó depositada al publicarlo.")))
        return out

    m = MenuCoop(app, p, tr("Salas cooperativas y tablón de encargos"), fuente,
                 intro=tr("Salas de 2 a 4 jugadores para una actividad en común y encargos pagados entre jugadores."))
    app.abrir(m)