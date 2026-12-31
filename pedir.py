"""Arma pedido.json: vuelve a medir los canales del nicho, el nuestro, y busca lo nuevo de los últimos días.
uso: python3 pedir.py [dias]   (correr en la rama, commit y push: el workflow deja datos/nicho.json y datos/nuevos.json)"""
import csv,datetime as dt,json,sys
d=int(sys.argv[1]) if len(sys.argv)>1 else 10
R=list(csv.DictReader(open('/mnt/project-files/research/data/competitors.csv',encoding='utf-8-sig')))
C=[r['id'] for r in R if r['idioma']=='es' and r['juego']=='Roblox' and float(r['mediana_recientes'] or 0)>=20000]
C.append('UCCi2Tk7zbY1k7YrjSWg1ceA')   # Tino Blox
E=json.load(open('canales_extra.json'));C+=[x for x in (E.values() if isinstance(E,dict) else E) if x not in C]
desde=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=d)).strftime('%Y-%m-%dT00:00:00Z')
Q=[['mi maestra roblox historia','viewCount'],['mi mamá roblox historia animada','viewCount'],['historia roblox animada','viewCount'],['mi hermano roblox historia','viewCount'],['mi papá roblox historia narrada','viewCount'],['un millón reto roblox historia','viewCount'],['mi crush roblox historia','viewCount'],['mi mejor amigo me traicionó roblox','viewCount'],['brainrot roblox historia español','viewCount'],['roblox shorts español historia','date']]
json.dump({'fase':'semana','tareas':[{'fase':'canales','salida':'nicho','canales':C},{'fase':'descubrir','salida':'nuevos','desde':desde,'max_busquedas':12,'cuadrantes':{'rb_es':{'idioma':'es','busquedas':Q}}}]},open('pedido.json','w'),ensure_ascii=False,indent=1)
print(len(C),'canales,',len(Q),'búsquedas desde',desde)
