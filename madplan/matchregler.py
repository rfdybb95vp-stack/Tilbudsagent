import re

REGLER = {}
KATEGORIER = {}

def tilfoej(kategori, tekst):
    for linje in tekst.strip().splitlines():
        if not linje.strip():
            continue
        noegle, under, positiv, negativ = linje.split(";")
        REGLER[noegle] = (
            under.split(","),
            positiv,
            negativ or r"(?!)"
        )
        KATEGORIER[noegle] = kategori.split(",")

tilfoej("frugt-og-groent", """
aeble;aeble;æble;juice|mos|eddike|tørret|kiks
agurk;agurk;agurk;sylt|cornichon|frø|plante
asparges;asparges;asparges;kartof|broccoli|suppe
aubergine;aubergine;aubergin;dip|pickle|grillet|ærter|frø
avocado;avocado;avocado;dip|olie|guacamole|ranch|kit
champignon;champignon;champignon;brun|suppe|sauce|konserves
champignon_brune;champignon;brun.*champignon|champignon.*brun;suppe|sauce
citron;citron;citron;juice|saft|olie|skal|klementin
dild;dild-frisk;dild;tørret|dressing|frø
foraarsloeg;foraarsloeg;forårsløg;chips|sauce|frø
graeskar;graeskar;græskar;kerner|frø|suppe|olie
groenkaal;groenkaal;grønkål;chips|mix|blanding
gulerod;gulerod,gulerodder;gulerød|gulerod;juice|mix|blanding
hvidkaal;hvidkaal;hvidkål;salat|mix|sylt
hvidloeg;hvidloeg;hvidløg;pulver|olie|pasta|marineret
ingefaer;ingefaer;ingefær;pulver|shot|sylt|juice
kartofler;kartofler,bagekartofler; kartof|^kartof;sød|søde|chips|mos|fritter|fløde
koriander;koriander-frisk;koriander;frø|stødt|tørret
lime;lime;lime;juice|saft|olie
loeg;loeg,gule-loeg;løg;rødløg|hvidløg|forårsløg|skalott|ristet|pulver
mango;mango;mango;juice|tørret|chutney|mix
pak_choi;pak-choi,pak-choy;pak choi|pak choy;mix|frø
pastinak;pastinak;pastinak;mix|mos
peberfrugt;peberfrugt;peberfrugt;fyldt|grillet|sylt|mix
persille;persille-frisk;persille;tørret|sauce
porre;porre;porre;mix|suppe
radiser;radiser,radise;radis;frø|mix
roedbede;roedbede;rødbed;sylt|juice|salat
roedloeg;roedloeg;rødløg;sylt|ristet
rosenkaal;rosenkaal;rosenkål;mix|blanding
salat;salat,iceberg,hjertesalat,romainesalat;iceberg|hjertesalat|romaine|salat;dressing|pasta|kartoffel|kylling|kit
selleri;knoldselleri,selleri;knoldselleri;blad|stang|salt
soed_kartoffel;soede-kartofler,soed-kartoffel;søde? kartof;fritter|chips|mos
spidskaal;spidskaal;spidskål;mix|salat
squash;squash;squash|courgette;mix|frø
tomat;tomat,tomater,cherrytomat,cherrytomater;tomat;puré|pure|sauce|hakket|soltørret|dåse|ketchup
""")

tilfoej("frugt-og-groent,frost", """
blomkaal;blomkaal,frost-blomkaal;blomkål;mix|blanding|broccoli|ris|gratin
broccoli;broccoli,frost-broccoli;broccoli;mix|blanding|blomkål|gulerod|gratin|pasta|salat
""")

tilfoej("frost", """
aerter;frost-aerter,frost-aerter-groenne;ærter;mix|blanding|sukkerærter|gule|kikærter
edamame;frost-edamamebonner;edamame;bælg|pods|mix|blanding
spinat;frost-spinat;spinat;fløde|stuvet|mix
""")

tilfoej("koed-og-fisk", """
flaeskesteg;flaeskesteg;flæskesteg;stegt|sandwich|pålæg|sauce
grisekoed;svinekoed-i-tern,grisekoed-i-tern;svinekød|grisekød;marineret|stegt|hakket
hakket_grisekoed;hakket-svinekoed,hakket-grisekoed;hakket.*(svin|gris);kalv|okse|blanding|grønt
hakket_kalkun;hakket-kalkun;hakket.*kalkun;blanding|grønt
hakket_kylling;hakket-kylling;hakket.*kylling;blanding|grønt
hakket_oksekoed;hakket-oksekoed;hakket.*okse;grønt|blanding|gris|svin|kalv|plante|burger
kalkunbryst;kalkunbryst;kalkunbryst;pålæg|røget|stegt|marineret
kyllingebryst;kyllingebryst,kyllingebrystfilet;kyllingebryst;paneret|marineret|stegt|pålæg|med ben
kyllingelaar;kyllingelaar,kyllingeunderlaar;kyllingelår|kyllingeunderlår;marineret|stegt|paneret
oksebov;oksebov;oksebov;marineret|stegt
oksebsteak;oksesteak,okseboef;oksesteak|oksebøf;hakket|marineret|stegt
oksekoed_i_tern;oksekoed-i-tern;oksekød.*tern|oksetern;marineret|stegt
svinekoteletter;svinekoteletter,koteletter;kotelet;marineret|stegt|paneret
svinemoerbrad;svinemoerbrad;svinemørbrad;marineret|stegt
svinenakke;svinenakke,nakkefilet;svinenakke|nakkefilet;marineret|stegt
""")

tilfoej("koed-og-fisk,mejeri-og-koel", """
bacon;bacon;bacon;stegt|hot honey|postej|sauce|salat|kalkun|kylling|vegansk
poelser;poelser,grillpoelser,frankfurter;pølser|frankfurter;vegetar|vegansk|kylling|kalkun|cocktail
skinke;skinke,skinketern;skinke;salat|kalkun|kylling|vegansk
""")

tilfoej("mejeri-og-koel", """
aeg;aeg,oeko-aeg,frilandsaeg;\\bæg\\b;chokolade|nudler|pasta|salat|kogte|æggehvide|æggeblomme
floede;piskefloede;piskefløde;syrnet|plante|havre|soja
gaer;gaer-frisk;gær;tør|pulver|flager
maelk;maelk,letmaelk,soedmaelk,minimaelk,skummetmaelk; mælk|mælk;syrnet|kakao|havre|soja|mandel|pulver|kærne
mozzarella;mozzarella;mozzarella;vegansk|plante|mix
parmesan;parmesan,parmigiano-reggiano;parmesan|parmigiano;vegansk|mix
revet_ost;revet-ost;revet.*ost;vegansk|plante
smoer;smoer;smør;blandingsprodukt|smørbar|margarine|hvidløg|plante
tofu;tofu;tofu;marineret|røget|krydret|silke
""")

tilfoej("broed-og-kager", """
burgerboller;boller,burgerboller;burgerboller|burgerbolle;fyldt|færdigburger
naanbroed;naan,naanbroed;naan;fyldt
pitabroed;pitabroed;pita;fyldt
rugbroed;rugbroed;rugbrød;chips|snack|sandwich|rasp
tortilla;tortilla,tortillawraps;tortilla|wrap;chips|fyldt|kit
""")

tilfoej("mejeri-og-koel,frost", """
butterdej;butterdej;butterdej;fyldt|tærte|bagt
filodej;filodej;filodej;fyldt|bagt
""")

tilfoej("kolonial", """
ananas;ananas-doese,ananas;ananas;juice|tørret|sauce|salsa|marmelade
bagepulver;bagepulver;bagepulver;brunt|krydderier
balsamico;balsamico;balsamico;glaze|crema|dressing|honning|hindbær|appelsin|granatæble
basilikum;basilikum-toerret;basilikum;pesto|sauce|olie|frisk
belugalinser;belugalinser,linser-beluga;belugalinser|beluga linser;kogt|dåse|spiseklar
bulgur;bulgur;bulgur;quinoa|pasta|kylling|salat|kogt|bønner
cashewnoedder;cashewnoedder;cashew;ristet|saltede|chokolade|mix|smør
chili;chili-toerret;chili;sauce|olie|frisk|mix
couscous;couscous;couscous;salat|kogt|mix
groenne_linser;linser-groenne;grønne linser;kogt|dåse|spiseklar
gule_aerter;gule-aerter;gule ærter;færdig|suppe|kogt
gurkemeje;gurkemeje;gurkemeje;frisk|kapsler|shot
hakkede_tomater;hakkede-tomater;hakkede tomater|flåede tomater;sauce|basilikum|chili|hvidløg
havregryn;havregryn;havregryn;grød|mix|müsli
honning;honning;honning;sennep|sirup|glaze
hvedemel;hvedemel;hvedemel;mix|blanding|selvhævende
hvide_boenner;hvide-boenner-doese;hvide bønner|cannellini;tomatsauce|tørrede|mix
kanel;kanel;kanel;stang|stænger|sukker|mix
kapers;kapers;kapers;kapersbær|mix
karry;karry;karry;pasta|sauce|dressing|suppe
kidneyboenner;kidneyboenner-doese;kidney;tørrede|chili|mix
kikaerter;kikaerter-doese;kikærter;tørrede|mel|ristede|hummus|mix
kokosmaelk;kokosmaelk;kokosmælk;drik|pulver|creme
kokosmel;kokosmel,revet-kokos;kokosmel|revet kokos;affedtet|sukker|chips
lasagneplader;lasagneplader;lasagneplader;frisk|fyldt|færdig
majs;majs-doese;majs;popcorn|mel|kolber|babymajs|mix
mandler;mandler;mandler;saltede|ristet|chokolade|mel|smør|mix
nudler;nudler,aeggenudler;nudler;instant|suppe|risnudler|glasnudler|kogt
oliven;oliven-groenne,oliven-sorte;oliven;olie|tapenade|fyldt|mix
oregano;oregano,oregano-toerret;oregano;frisk|mix
paprika;paprika;paprika;røget|mix|chips
pasta;fusilli,penne,spaghetti,tagliatelle,farfalle,macaroni;pasta|fusilli|penne|spaghetti|tagliatelle|farfalle|macaroni;sauce|fyldt|kogt|frisk|salat
peanutbutter;peanut-butter,peanutbutter;peanut.?butter|jordnøddesmør;chokolade|proteinbar
peber;peber,sort-peber;sort peber|peber sort;hel|hvid|citron|mix
perlebyg;perlebyg;perlebyg;kogt|salat|mix
quinoa;quinoa;quinoa;kogt|salat|mix|bulgur
rapsolie;rapsolie;rapsolie;blanding|citron|chili|spray
rasp;rasp;rasp;panko|krydret
ris;ris,basmatiris,jasminris,basmati-ris,jasmin-ris;ris|basmati|jasmin;risotto|grød|kogt|mix|nudler|kiks|mel|vildris
risnudler;risnudler;risnudler;instant|suppe|kogt
risottoris;risottoris;risottoris|arborio|carnaroli;mix|færdig|kogt
roede_linser;linser-roede,roede-linser;røde linser;kogt|dåse|spiseklar
rosmarin;rosmarin,rosmarin-toerret;rosmarin;frisk|olie|mix
salt;salt;fint salt|fint havsalt;flager|grov|krydder|hvidløg
sennep;sennep,sennep-soed,sennep-dijon;sennep|dijon;dressing|honning|frø|pulver
sesamfroe;sesamfroe;sesamfrø;olie|tahin|mix
sojasauce;sojasauce,soyasauce;soja.?sauce|soya.?sauce;sød|teriyaki|mix
soltoerrede_tomater;soltoerrede-tomater;soltørrede tomater;pesto|sauce|mix
sorte_boenner;sorte-boenner-doese;sorte bønner;tørrede|mix
spidskommen;spidskommen;spidskommen;hel|frø|mix
tahin;tahin,tahini;tahin|sesampasta;dressing|sauce
timian;timian,timian-toerret;timian;frisk|mix
tomatpure;tomatpure;tomatpuré|tomatpure;sauce|ketchup|mix
""")

# Fjern utilsigtede mellemrum i regex.
for k, (under, pos, neg) in REGLER.items():
    REGLER[k] = (under, pos.strip(), neg)
    re.compile(pos.strip())
    re.compile(neg)
