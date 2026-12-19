"""Comprobador cruzado de integridad (lint) para datos y mods de Puerto Bravo.

Detecta:
- Identificadores duplicados dentro de cada sección de lista.
- Ciclos en dependencias de tareas o cadenas («depende_de» / «requisito»).
- Referencias rotas en grafos de salas/nodos («conexiones» que apuntan a nodos inexistentes)
  y nodos sin salida (posibles callejones sin salida).
- Pérdida de información al serializar/deserializar en JSON (prueba de ida y vuelta).
"""
import json


def comprobar_ids_duplicados(secciones):
    """Devuelve lista de incidencias por identificadores duplicados."""
    errores = []
    for nombre, entradas in (secciones or {}).items():
        if not isinstance(entradas, list):
            continue
        vistos = set()
        for it in entradas:
            if not isinstance(it, dict) or not it.get("id"):
                continue
            ident = str(it["id"])
            if ident in vistos:
                errores.append(f"{nombre}: id duplicado «{ident}»")
            vistos.add(ident)
    return errores


def comprobar_ciclos(entradas, campo="depende_de"):
    """Detecta ciclos en cadenas de requisitos usando búsqueda en profundidad."""
    grafo = {}
    for it in (entradas or []):
        if isinstance(it, dict) and it.get("id"):
            deps = it.get(campo)
            if isinstance(deps, str):
                deps = [deps] if deps else []
            key = str(it["id"])
            grafo.setdefault(key, []).extend(str(d) for d in (deps or []) if d)
    errores = []
    estado = {}  # 1 = visitando, 2 = visitado

    def dfs(nodo):
        est = estado.get(nodo, 0)
        if est == 1:
            errores.append(f"ciclo detectado en «{nodo}»")
            return
        if est == 2:
            return
        estado[nodo] = 1
        for nxt in grafo.get(nodo, []):
            dfs(nxt)
        estado[nodo] = 2

    for n in grafo:
        dfs(n)
    return errores


def comprobar_grafo_salas(salas):
    """Valida conexiones de un diccionario de salas o nodos."""
    errores = []
    if not isinstance(salas, dict):
        return ["salas debe ser un diccionario"]
    ids = set(salas.keys())
    for sid, cfg in salas.items():
        if not isinstance(cfg, dict):
            errores.append(f"sala «{sid}» no es un diccionario")
            continue
        conns = cfg.get("conexiones") or []
        for dest in conns:
            if dest not in ids:
                errores.append(f"sala «{sid}» enlaza a destino inexistente «{dest}»")
        if not conns and not cfg.get("salida"):
            errores.append(f"sala «{sid}» no tiene conexiones ni está marcada como salida")
    return errores


def comprobar_ida_y_vuelta_json(datos):
    """Verifica que una estructura de datos sobrevive a dumps/loads sin pérdida."""
    volcado = json.dumps(datos, ensure_ascii=False, sort_keys=True)
    recargado = json.loads(volcado)
    return recargado == datos


def auditar_mod(datos):
    """Ejecuta todas las comprobaciones cruzadas sobre un paquete de datos."""
    errores = []
    errores.extend(comprobar_ids_duplicados(datos))
    if isinstance(datos, dict) and isinstance(datos.get("misiones"), list):
        errores.extend(comprobar_ciclos(datos["misiones"], "depende_de"))
    for sitio in (datos or {}).get("sitios_expedicion", []) if isinstance(datos, dict) else []:
        if isinstance(sitio, dict) and "salas" in sitio:
            errores.extend(comprobar_grafo_salas(sitio["salas"]))
    if isinstance(datos, dict) and "acciones_mod" in datos:
        errores.extend(comprobar_acciones_mod(datos["acciones_mod"]))
    if not comprobar_ida_y_vuelta_json(datos):
        errores.append("fallo en la serialización de ida y vuelta JSON")
    return errores


def comprobar_acciones_mod(acciones):
    """Comprueba integridad básica de acciones declarativas de mods."""
    errores = []
    if not isinstance(acciones, list):
        return ["acciones_mod debe ser una lista"]
    for it in acciones:
        if not isinstance(it, dict):
            errores.append("acciones_mod: entrada no es un diccionario")
            continue
        if not it.get("id") or not it.get("texto"):
            errores.append(f"acciones_mod: falta id o texto en {it.get('id', '?')}")
        raw_coste = it.get("coste_dinero", 0)
        if raw_coste is not None and raw_coste != "":
            try:
                if int(raw_coste) < 0:
                    errores.append(f"acciones_mod: coste_dinero negativo en «{it.get('id')}»")
            except (TypeError, ValueError):
                errores.append(f"acciones_mod: coste_dinero no numérico en «{it.get('id')}»")
    return errores
