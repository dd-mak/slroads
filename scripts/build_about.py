"""Generate the project introduction in English and Krio from the saved atlas."""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://dd-mak.github.io/slroads/'
OSM = 'https://www.openstreetmap.org/copyright'
USL = 'https://dspace.usl.edu.sl/'
NJALA = 'https://njala.edu.sl/research/institutes/institute-geography-and-development-studies'
GEOFABRIK = 'https://download.geofabrik.de/africa/sierra-leone/index.html'

EN = dict(lang='en', file='about.html', about='About the project', country='Sierra Leone', title='An open mapping atlas for Sierra Leone', description='Explore Sierra Leone’s roads and railways and analyse neighbourhoods in Freetown. Free OpenStreetMap tools and data for mapping, teaching and urban research.',
 intro='SLRoads is an independent OpenStreetMap atlas for Sierra Leone. The national map lets you inspect the transport network. The Freetown tools let you ask how a neighbourhood is connected and which everyday services are mapped there. Both are free to use in English and Krio.',
 national='Explore Sierra Leone', city='Open Freetown analysis',
 plate='Sierra Leone · Main roads in OpenStreetMap', alt='Main road network of Sierra Leone, with Freetown marked on the west coast.',
 nation_head='Across Sierra Leone', nation='Explore the country’s roads, paths and railways. Compare road classes and surface tags, focus on the routes you need, and export road data for your own map or analysis. Missing surface tags are leads for survey work; they do not mean the roads are unpaved.',
 city_head='Inside Freetown', city_intro='Use these tools to compare neighbourhoods, plan fieldwork or check what OpenStreetMap still needs:',
 tools=[
 ('Density and mix of places','See where shops, schools, clinics and other services cluster. The mix view shows which types are mapped together.'),
 ('Healthcare proximity','Check straight-line distance to the nearest mapped health facility. Compare it with the route people can actually walk.'),
 ('Street connections','Find streets that are easy to reach with few turns, or that sit on many such routes. These measures are not traffic counts.'),
 ('Circular study area','Draw the same radius around two locations and compare mapped road length and surface-tag gaps.'),
 ('School density','Inspect mapped schools on their own. A blank cell is a prompt to check a local source, not proof that no school exists.')],
 school='Explore walking access to schools', learn_head='For teaching and urban research', learn='Free data matters when a class cannot buy a commercial dataset, and when another researcher needs to repeat the work. OpenStreetMap gives students, local mappers and researchers in Sierra Leone and across Africa a shared starting point. Funding teaching, local surveys and publication in the languages people use makes that data more useful.',
 classwork='A practical exercise for classes at Fourah Bay College, Njala University or elsewhere: choose two 500 m circles in Freetown, compare street coverage and mapped services, then check a small sample in the field. Report the data date, what you verified and what is still unknown.',
 notice='Independent teaching suggestion; no university affiliation is implied.', sources_head='Data and attribution', snapshot='National snapshot and update date', citydata='Freetown street-network data', extract='Geofabrik source extract', credit='Map data © OpenStreetMap contributors (ODbL).')

KRI = dict(lang='kri', file='about-kri.html', about='Bɔt di prɔjɛkt', country='Salone', title='Opin map fɔ Salone', description='Luk rod ɛn relwey dɛn na Salone ɛn stɔdi eria dɛn na Fritɔŋ. Fri OpenStreetMap tul ɛn data fɔ mapa, ticha ɛn risacha dɛn.',
 intro='SLRoads na indipɛndɛnt OpenStreetMap fɔ Salone. Di kɔntri map de sho rod ɛn relwey dɛn. Di Fritɔŋ tul dɛn de ɛp yu stɔdi aw rod dɛn jɔyn ɛn usay savis dɛn de pan di map. Yu kin yuz ɔl fri na Inglish ɛn Krio.',
 national='Luk di Salone map', city='Opin di Fritɔŋ stɔdi',
 plate='Salone · Men rod dɛn na OpenStreetMap', alt='Men rod dɛn na Salone; Fritɔŋ de na di wɛst kost.',
 nation_head='Na ɔl Salone', nation='Luk rod, futpat ɛn relwey dɛn na di kɔntri. Kɔmpia kayn rod ɛn sɔfɛs tag dɛn. Dawnlod rod data fɔ mek yu yon map ɔ fɔ risach. If sɔfɛs tag nɔ de, chɛk di rod; dat nɔ min se na grɔn rod.',
 city_head='Insay Fritɔŋ', city_intro='Yuz dɛn tul ya fɔ kɔmpia eria dɛn, plan wɔk pan di grɔn ɔ chɛk wetin OpenStreetMap stil nid:',
 tools=[
 ('Aw plɛnti ples dɛn de ɛn di kayn dem','Si usay shap, skul, klinik ɛn ɔda savis dɛn de klos togɛda. Di map de sho di difrɛn kayn ples dɛn we de togɛda.'),
 ('Distans to ɛlt savis','Chɛk stret distans to di ɛlt senta we nia pas pan di map. Kɔmpia am wit di rod we pipul kin waka.'),
 ('Aw rod dɛn jɔyn','Si wich rod dɛn yu kin rich wit smɔl tɔn, ɔ wich wan de pan plɛnti rod. Dis nɔ bi trafik kɔnt.'),
 ('Stɔdi sakul','Put di sem sayz sakul na tu difrɛn ples. Kɔmpia rod lɛng ɛn usay sɔfɛs tag dɛn nɔ de.'),
 ('Aw plɛnti skul dɛn de pan di map','Luk skul dɛn ɔnlɛ. If wan sɛl ɛmti, chɛk wan lokal sɔs. Dat nɔ min se skul nɔ de.')],
 school='Luk aw pipul kin waka go skul', learn_head='Fɔ tichin ɛn siti risach', learn='Fri data impɔtant if klas nɔ ebul fɔ pe fɔ data, ɛn if ɔda risacha want du di sem stɔdi. OpenStreetMap gi studɛnt, mapa ɛn risacha dɛn na Salone ɛn ɔda pat na Afrika wan ples fɔ bigin. Sɔpɔt tichin, wɔk pan di grɔn ɛn di langwej dɛn we pipul de yuz.',
 classwork='Wan ɛksasayz fɔ klas na Fourah Bay College, Njala University ɔ ɔda ples: pik tu 500 m sakul na Fritɔŋ. Kɔmpia rod ɛn savis we de pan di map, dɛn go chɛk sɔm na di grɔn. Rayt di data det, wetin yu dɔn chɛk ɛn wetin yu stil nɔ no.',
 notice='Dis na aydía fɔ tichin; i nɔ bi yunivasiti patnaship.', sources_head='Data ɛn krɛdit', snapshot='Data fɔ Salone ɛn di det', citydata='Fritɔŋ rod nɛtwɔk data', extract='Geofabrik fayl', credit='Map data © OpenStreetMap contributors (ODbL).')

EN.update(
 title="Sierra Leone’s open mapping atlas", field="SLRoads Field Guide",
 plate="Freetown · Street segments in the analysis window",
 alt="Map of the Freetown streets used in the street-network analysis.",
 national_method="The saved road and path layer contains 111,427 unique OpenStreetMap ways from the 10 December 2026 Geofabrik extract. Ways are grouped into seven road and path classes. For surface completeness, compare kilometres with a recognised surface to total eligible kilometres. The unpaved share uses only kilometres with a recognised surface; unknown kilometres are shown separately. History has one comparable baseline so far. The rail layer is separate from these road counts.",
 city_intro="Choose a layer, enable analysis and click a cell or street segment to inspect the value. The live places layers use an approximate window around Freetown, not the city’s administrative boundary. The school walking-access layer and the street-network model are saved releases.",
 stats=[("225 m","Across each hexagon"),("800 m","Street-network distance"),("12,440","Modelled street segments")],
 tools=[
 ("Point-of-interest density","Counts OpenStreetMap places in hexagons 225 m across (about 0.044 km²). Filter food and drink, retail, education, healthcare or other services. Records are deduplicated by object ID, so a venue mapped as both a point and an area can still count twice. Colour breaks are recalculated for each filter; compare the counts, not the colours."),
 ("Functional diversity","Measures how evenly mapped places are spread across those five categories. Normalised Shannon entropy runs from 0 (one category) to 1 (all five equally represented). A cell needs at least five mapped places. It describes the mix of mapped functions, not population or land use."),
 ("Healthcare proximity","Measures straight-line distance from the centre of an occupied places cell to a mapped hospital, clinic or doctor within the study window. Pharmacies and facilities outside the window are excluded. The fixed bands are 250, 500, 1,000 and 1,500 m. The map does not account for hills, crossings, opening hours or capacity."),
 ("Angular integration","Highlights streets that connect to the local network with relatively few changes in direction. The Cityseer model uses 12,440 street segments, an 800 m network radius and an 800 m buffer around the study window. This is the 8 December 2026 model; high scores do not mean high footfall."),
 ("Angular choice","Highlights segments that lie on many least-turn routes within the same 800 m network radius. A high score is a reason to test a street’s role on the ground, not a traffic count. Compare choice and integration using the same release."),
 ("Circular study area","Select 250 m to 10 km in Freetown. The tool clips the currently selected and loaded road geometries to the circle, then sums their length and counts distinct OSM ways. At the example pin, with local roads on and tracks and paths off, the 500 m circle contains 14.83 km; 5.00 km have no recognised surface. The radius is straight-line, not a walking catchment."),
 ("Walking access to schools","From the midpoint of each mapped street or path segment, estimate the shortest distance along the pedestrian network to a connected school. Bands are 400, 800, 1,200 and 1,600 metres, with disconnected segments shown separately. Use the circle to compare mapped network length within 800 m of a school. Optional school and university markers are off by default; universities are not routing destinations. Distances are not travel times, safety ratings or school catchment areas.")
 ])
KRI.update(
 title="Opin map fɔ Salone", field="SLRoads Map Gayd",
 plate="Fritɔŋ · Pɔtin fɔ rod dɛn na di stɔdi eria",
 alt="Map fɔ rod dɛn we di Fritɔŋ stɔdi yuz.",
 national_method="Di 10 Disɛmba 2026 Geofabrik fayl gɛt 111,427 OSM we fɔ rod ɛn futpat na sɛvin grup. Fɔ chɛk sɔfɛs, kɔmpia kilomita we gɛt sɔfɛs we di map sabi wit ɔl kilomita we di kɔnt yuz. Wi kɔnt grɔn rod pan kilomita we gɛt sɔfɛs we wi sabi; di wan dɛn we nɔ klia de sepret. Na wan det nɔmɔ wi gɛt yet fɔ kɔmpia chenj. Di relwey data de sepret.",
 city_intro="Pik wan tul, tɔn di stɔdi ɔn ɛn klik sɛl ɔ pɔtin fɔ rod fɔ si di nɔmba. Di eria fɔ di layv ples dɛn pas na rɔnd Fritɔŋ; i nɔ bi di ɔfishal bɔnda. Wi dɔn sev di skul ɛn rod nɛtwɔk data.",
 stats=[("225 m","Di sayz fɔ wan sɛl"),("800 m","Distans pan di rod"),("12,440","Pɔtin fɔ rod dɛn")],
 tools=[
 ("Aw plɛnti ples dɛn de pan di map","Wi kɔnt OpenStreetMap ples dɛn na 225 m sɛl (abawt 0.044 km²). Pik it ɛn drink, shɔp, ɛdyukeshɔn, ɛlt ɔ ɔda savis. Wi kɔnt ɛni OSM ID wan tɛm, bɔt wan ples we dɛn map as pɔynt ɛn eria kin kɔnt tu tɛm. Di kɔlɔ klas de chenj wit di grup; kɔmpia kɔnt, nɔ bi kɔlɔ."),
 ("Miks fɔ ples dɛn","Wi yuz Shannon entropy fɔ chɛk aw di fayv grup de balɛns. 0 min se na wan grup nɔmɔ; 1 min se ɔl fayv grup gɛt di sem kɔnt. Wi yuz sɛl we gɛt fayv ples ɔ mɔ. Dis na miks fɔ wetin de pan di map, nɔ bi kɔnt fɔ pipul."),
 ("Distans to ɛlt savis","Wi mɛzhɔ stret distans frɔm di sɛnta fɔ sɛl we gɛt ples to di nia ɔspitul, klinik ɔ dɔkta we de insay di stɔdi eria. Wi nɔ kɔnt famasi ɔ ples na dɔsayd. Di grup dɛn de na 250, 500, 1,000 ɛn 1,500 m. Wi nɔ kɔnt il, krɔsin, opin tɛm ɔ aw plɛnti pipul di ples kin tek."),
 ("Angular integration","Di tul sho rod dɛn we yu kin yuz fɔ rich ɔda rod wit smɔl tɔn. Di Cityseer mɔdɛl fɔ 8 Disɛmba 2026 yuz 12,440 pɔtin fɔ rod, 800 m pan di rod ɛn 800 m we rɔnd di stɔdi eria. Di nɔmba nɔ sho aw plɛnti pipul waka de."),
 ("Angular choice","Di tul sho pɔtin fɔ rod we de pan plɛnti rod we nid smɔl tɔn insay 800 m. Ay nɔmba kin ɛp yu pik usay fɔ go chɛk; i nɔ bi trafik kɔnt."),
 ("Stɔdi sakul","Pik 250 m go rich 10 km na Fritɔŋ. Wi mɛzhɔ di pɔtin dɛn insay di sakul fɔ rod we yu dɔn lod ɛn pik, dɛn wi kɔnt difrɛn OSM we dɛn. Na di ɛgzampul pin wit lokal rod ɔn ɛn trɛk ɛn futpat ɔf, 500 m sakul gɛt 14.83 km. Sɔfɛs fɔ 5.00 km nɔ klia. Na stret distans, nɔ bi aw fa yu kin waka."),
 ("Waka go skul","Frɔm di midul pan rod ɔ futpat, wi ɛstimɛt di shotest waka distans go na di nia skul we jɔyn wit di rod. Di grup dɛn na 400, 800, 1,200 ɛn 1,600 m. Rod we nɔ jɔyn wit skul de sepret. Yuz di sakul fɔ kɔmpia waka rod lɛng insay 800 m. Skul ɛn yunivasiti pɔynt dɛn de ɔf fɔ bigin. Yunivasiti nɔ de insay di waka kɔnt. Dis nɔ sho waka tɛm ɔ if di rod sef.")
 ])

EN.update(
 mission_head="Our mission",
 mission="Make geographic data about Sierra Leone free to use, easy to check and useful for local decisions. SLRoads turns OpenStreetMap into practical tools for people who map streets and services, teach geography, or study how neighbourhoods work. It starts with Sierra Leone’s transport network and goes deeper in Freetown.",
 mission_work="A gap on the map is a lead for local verification. A road without a surface tag is a survey priority, not an unpaved road. If fieldwork confirms a change, contribute the correction back to OpenStreetMap so it benefits everyone, not just this atlas.",
 open_head="Open data and reuse",
 open_intro="Use the atlas without an account. Download the road selection as GeoJSON for QGIS or as CSV for a spreadsheet. For a repeatable study, keep the extract date, study boundary and filters with your results. The live places layers can change between sessions.",
 open_links=["Snapshot date and file index","Road quality by class","Freetown street-network GeoJSON","Freetown walking network and education data"],
 terms="Credit OpenStreetMap and its contributors when reusing the map data. If you publicly share an adapted OSM database, the ODbL share-alike terms apply. The SLRoads code has a separate MIT licence.",
 license="OSM data licence (ODbL)", code_license="Source code licence (MIT)",
 partner_head="Work with SLRoads",
 partner_intro="Start with one local question, one study area and a result others can check. These are invitations to collaborate, not announcements of existing partnerships.",
 partners=[
 ("Universities and research groups","Co-design a GIS practical, supervise a student field survey or test whether a Freetown indicator matches observations on the ground."),
 ("Local authorities and civil society","Compare a road or service inventory with mapped records. Agree which data may be reused, run a small validation pilot and publish the findings and limitations."),
 ("OpenStreetMap communities","Review gaps, organise a survey, improve the Krio wording, or test methods and mapping instructions before others reuse them.")],
 propose="Propose a collaboration",
 proposal="In the public GitHub issue, share the area, question, available data and its licence, and what you can contribute. Leave out contact details and sensitive records.",
 )
KRI.update(
 mission_head="Wetin wi want du",
 mission="Wi want mek Salone map data fri fɔ yuz, izi fɔ chɛk ɛn useful fɔ lokal disizhɔn. SLRoads yuz OpenStreetMap fɔ mek tul fɔ mapa dɛn, ticha dɛn ɛn pipul we de stɔdi aw eria dɛn wɔk. Wi bigin wit transmɔt pan ɔl Salone ɛn wi luk Fritɔŋ mɔ klos.",
 mission_work="If somtin nɔ de pan di map, na tin fɔ go chɛk. If rod nɔ gɛt sɔfɛs tag, dat nɔ min se na grɔn rod. We yu chɛk am na di grɔn ɛn yu si chenj, kɔrɛkt am na OpenStreetMap so ɔlman kin yuz di kɔrɛkshɔn.",
 open_head="Opin data ɛn aw fɔ yuz am",
 open_intro="Yuz di map witawt akaunt. Dawnlod di rod dɛn we yu pik as GeoJSON fɔ QGIS ɔ CSV fɔ spreadsheet. Fɔ mek ɔda pɔsin du di sem stɔdi, kip di data det, di bɔnda ɛn di filta dɛn we yu yuz. Di layv data fɔ ples dɛn kin chenj.",
 open_links=["Data det ɛn fayl list","Rod kwaliti bay kayn","Fritɔŋ rod nɛtwɔk GeoJSON","Fritɔŋ waka rod ɛn skul data"],
 terms="Gi OpenStreetMap ɛn di pipul we mek di map krɛdit. If yu chenj di OSM database ɛn gi ɔlman am, fɔlo di ODbL rul fɔ gi am wit di sem laysɛns. Di kɔd fɔ SLRoads gɛt i yon MIT laysɛns.",
 license="Laysɛns fɔ OSM data (ODbL)", code_license="Laysɛns fɔ di kɔd (MIT)",
 partner_head="Wɔk wit SLRoads",
 partner_intro="Bigin wit wan lokal kwɛstyɔn, wan stɔdi eria ɛn rizɔlt we ɔda pipul kin chɛk. Wi de invayt pipul fɔ wɔk wit wi; dis nɔ bi nɔtis fɔ patnaship we dɔn de.",
 partners=[
 ("Yunivasiti ɛn risach grup dɛn","Mek GIS klas wɔk togɛda, gayd studɛnt fɔ go chɛk pan di grɔn ɔ si if wetin di Fritɔŋ map sho gri wit wetin pipul si."),
 ("Lokal kansul ɛn ɔganayzeshɔn dɛn","Kɔmpia rod ɔ savis list wit wetin de pan di map. Gri pan di data we wi kin yuz, chɛk wan smɔl eria ɛn she di rizɔlt ɛn wetin wi nɔ no."),
 ("OpenStreetMap grup dɛn","Chɛk wetin nɔ de pan di map, ɔganayz wɔk pan di grɔn, mɛnd di Krio wɔd dɛn ɔ tray di metɔd bifo ɔda pipul yuz am.")],
 propose="Sɔjɛst aw wi kin wɔk togɛda",
 proposal="Na di opin GitHub ishyu, rayt di eria, di kwɛstyɔn, di data ɛn i laysɛns, ɛn wetin yu kin du. Nɔ put prɛvit nɔmba, adrɛs ɔ rɛkɔd de.",
 )

def page(v):
    e=escape
    k=v['lang']=='kri'
    atlas='./?lang=kri' if k else './'
    city='./?view=freetown'+('&amp;lang=kri' if k else '')
    schools=city+'&amp;analysis=school-walk'
    canonical=SITE+v['file']
    seo=('Opin Map fɔ Salone ɛn Fritɔŋ Siti Stɔdi' if k else 'Sierra Leone Open Mapping Atlas and Freetown Urban Analysis')+' | SLRoads'
    info={'@context':'https://schema.org','@type':'AboutPage','name':seo,'description':v['description'],'url':canonical,'inLanguage':v['lang'],'isPartOf':{'@type':'WebSite','name':'SLRoads','url':SITE}}
    tools=''.join(f'<div><dt>{e(n)}</dt><dd>{e(t)}</dd></div>' for n,t in v['tools'])
    repo='https://github.com/dd-mak/slroads'
    odb='https://opendatacommons.org/licenses/odbl/1-0/'
    files=('data/meta.json','data/quality.json','data/freetown_syntax.geojson','data/freetown_school_access.json')
    datasets=''.join(f'<li><a href="{path}">{e(label)}</a></li>' for path,label in zip(files,v['open_links'],strict=True))
    partners=''.join(f'<div><dt>{e(n)}</dt><dd>{e(t)}</dd></div>' for n,t in v['partners'])
    jump=''.join(f'<a href="#{key}">{e(v[label])}</a>' for key,label in [('mission','mission_head'),('freetown','city_head'),('open-data','open_head'),('partnerships','partner_head')])
    stats=''.join(f'<div><b>{e(n)}</b><span>{e(t)}</span></div>' for n,t in v['stats'])
    return f'''<!doctype html>
<html lang="{v['lang']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(seo)}</title><meta name="description" content="{e(v['description'], quote=True)}">
<link rel="canonical" href="{canonical}"><link rel="stylesheet" href="about.css">
<meta property="og:type" content="website"><meta property="og:site_name" content="SLRoads">
<meta property="og:title" content="{e(seo, quote=True)}"><meta property="og:description" content="{e(v['description'], quote=True)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{SITE}slroads-field-guide.jpg">
<meta name="twitter:card" content="summary_large_image"><script type="application/ld+json">{json.dumps(info,ensure_ascii=False)}</script></head>
<body><main>
<nav class="folio" aria-label="SLRoads"><a href="{atlas}">{e(v["field"])}</a><span>{e(v['about'])}</span><span class="languages"><a href="about.html" lang="en"{'' if k else ' aria-current="page"'}>English</a><a href="about-kri.html" lang="kri"{' aria-current="page"' if k else ''}>Krio</a></span></nav>
<header class="opening"><div class="intro"><h1>{e(v['title'])}</h1><p>{e(v['intro'])}</p><nav class="map-links" aria-label="{e(v['country'])}"><a href="{atlas}">{e(v['national'])} ↗</a><a href="{city}">{e(v['city'])} ↗</a></nav></div>
<figure><img src="freetown-field-map.webp" width="760" height="592" alt="{e(v['alt'],quote=True)}"><figcaption>{e(v['plate'])} · <a href="{OSM}">© OSM</a></figcaption></figure></header>
<nav class="jump" aria-label="{e(v['about'])}">{jump}</nav>
<div class="chapters">
<section id="mission"><h2>{e(v['mission_head'])}</h2><p>{e(v['mission'])}</p><p>{e(v['mission_work'])}</p></section>
<section id="national"><h2>{e(v['nation_head'])}</h2><p>{e(v['nation'])}</p><p>{e(v['national_method'])}</p></section>
<section id="freetown"><h2>{e(v['city_head'])}</h2><p>{e(v['city_intro'])}</p><div class="method-stats">{stats}</div><dl>{tools}</dl><p class="map-links"><a href="{city}&amp;study=example">{'Opin di 500 m ɛgzampul' if k else 'Open the 500 m example'} ↗</a><a href="{schools}">{e(v['school'])} ↗</a></p></section>
<section id="open-data"><h2>{e(v['open_head'])}</h2><p>{e(v['open_intro'])}</p><ul class="downloads">{datasets}</ul><p>{e(v['terms'])}</p><p class="reference"><a href="{odb}">{e(v['license'])}</a> · <a href="{repo}/blob/main/LICENSE">{e(v['code_license'])}</a></p></section>
<section id="education"><h2>{e(v['learn_head'])}</h2><p>{e(v['learn'])}</p><p>{e(v['classwork'])}</p><p class="reference"><a href="{USL}">University of Sierra Leone</a> · <a href="{NJALA}">Njala University</a><br>{e(v['notice'])}</p></section>
<section id="partnerships"><h2>{e(v['partner_head'])}</h2><p>{e(v['partner_intro'])}</p><dl>{partners}</dl><p><a class="propose" href="{repo}/issues">{e(v['propose'])} ↗</a><br>{e(v['proposal'])}</p></section>
<section id="sources"><h2>{e(v['sources_head'])}</h2><p><a href="data/meta.json">{e(v['snapshot'])}</a> · <a href="data/freetown_syntax_meta.json">{e(v['citydata'])}</a> · <a href="{GEOFABRIK}">{e(v['extract'])}</a></p><p><a href="{OSM}">{e(v['credit'])}</a></p></section>
</div></main></body></html>'''

if __name__ == '__main__':
    for v in (EN, KRI):
        (ROOT/v['file']).write_text(page(v),encoding='utf-8')
