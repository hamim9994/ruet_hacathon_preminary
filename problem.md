|      |     |     | R   | U E T | C S E F | E S T     | 2 K 2 7 |     |
| ---- | --- | --- | --- | ----- | ------- | --------- | ------- | --- |
| BYTE |     |     |     |       |         | CITY      |         |     |
| BYTE |     |     |     |       |         | CITY      |         |     |
|      |     |     |     |       | AI      | Hackathon |         |     |
(cid:70)(cid:70)(cid:70)(cid:70)(cid:70)
|             |           | WANTED  |          | LEVEL:    | SHIPPED     |             |          |           |
| ----------- | --------- | ------- | -------- | --------- | ----------- | ----------- | -------- | --------- |
|             |           | MISSION |          | 01        | · ONLINE    | PRELIMINARY |          |           |
| NIGHT NIGHT |           |         |          |           | WATCH WATCH |             |          |           |
|             |           |         | THE      | RULE      | LANGUAGE    |             |          |           |
|             |           | 10      | DECEMBER |           | 2026 ·      | 6:00 PM     | -- 10:00 | PM        |
|             | ORGANIZED |         |          | BY:       | DEPARTMENT  |             | OF       | CSE, RUET |
| PRELIMINARY | PROBLEM   |         |          | STATEMENT |             |             |          |           |
RajshahiUniversityofEngineering&Technology·Rajshahi,Bangladesh

BYTECITY | AIHackathon·RUETCSEFest2K27 Contents
(cid:70)
CONTENTS
1 TheRuleLanguage 3
1.1 Structure. . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 3
1.2 Rulesetandrulefields. . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 4
1.3 Conditions. . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 4
1.4 Operators . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5
1.5 Facts. . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 5
1.6 Features. . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 6
1.7 Howthedeskspeaks . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 7
1.8 Whenarulesetcannotbecompiled: 422 . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . 9
2 KeywordTable 9
RULELANGUAGE 2/16 WANTEDLEVEL:SHIPPED

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |     |     |     |     |     |     | TheRuleLanguage |
| -------- | ----------------------------- | --- | --- | --- | --- | --- | --- | --------------- |
ABOUTTHISDOCUMENT
ThisisthecompaniontotheNightWatchProblemStatement. Itdefinesthelanguageofthebank’sfraud
rules,howthedeskspeakseachruleinEnglish,whattoanswerwhenarulesetcannotbecompiled,and
thekeywordtable: everyfactandfeaturearulecanuse. ReferencesoftheformProblemStatement §n
pointtothemaindocument.
| 01  | THE | RULE | LANGUAGE |     |     |     |     |     |
| --- | --- | ---- | -------- | --- | --- | --- | --- | --- |
Thebank’srulesareasmall,exactlanguage. Arulesetholdsrules. Arulehasacondition,anoutcomeand
astopflag. Conditionscomparefactswithvaluesusingoperators. Therulesetinforceforaneventistheone
fromSESSION_STARTorfromthelatestRULES_UPDATEbeforeit.
Thedeskspeaksitsrules. EachrulearrivesasonepieceofEnglish,itstext,saidthewayariskofficerwould
explainitoutloud: whattolookfor,andwhattodowhenitisfound. Onlyversion,default,andeachrule’sid,
priorityandenabledarriveasJSON.Thetextneverusescodenames. Itnameseveryfactbyitsmeaning,and
everysuchmeaningisdefinedinthekeywordtable(Section2). Yourjobisto:
1. linkeachphraseofthetexttoitskeyword;
2. rebuildtheexactrule(condition,outcomeandstop)inthelanguageofthissection;
3. runitexactly.
Everytextmeansexactlyonerule. Section1.7liststheconventionsthedeskalwaysfollowstomakesureofthat.
1.1 Structure
Whatyoureceive:
| ruleset | { "version": |         | string,       |     |           |            |           |     |
| ------- | ------------ | ------- | ------------- | --- | --------- | ---------- | --------- | --- |
|         | "default":   |         | { "decision": |     | decision, | "reason":  | reason }, |     |
|         | "rules":     |         | [ rule,       | ... | ] }       |            |           |     |
| rule    | { "id":      | string, | "priority":   |     | integer,  | "enabled": | boolean,  |     |
|         | "text":      | English |               | }   |           |            |           |     |
Whatatextmeans,writteninthislanguage:
| compiled  | rule | { "id": | string,      |             |           |           |         |     |
| --------- | ---- | ------- | ------------ | ----------- | --------- | --------- | ------- | --- |
|           |      | "when": | condition,   |             |           |           |         |     |
|           |      | "then": | {            | "decision": | decision, | "reason": | reason, |     |
|           |      |         |              | "freeze":   | boolean   | },        |         |     |
|           |      | "stop": | boolean      |             | }         |           |         |     |
| condition | {    | "fact": | keyword,     | "op":       | operator, | "value":  | value } |     |
|           | | {  | "all":  | [ condition, |             | ... ] }   |           |         |     |
|           | | {  | "any":  | [ condition, |             | ... ] }   |           |         |     |
|           | | {  | "not":  | condition    | }           |           |           |         |     |
Therearenofeaturedeclarations. Everyfeatureofthecontestisakeywordofthetable, andarulereadsitby
thatkeywordlikeanyotherfact.
| RULELANGUAGE |     |     |     |     |     | 3/16 |     | WANTEDLEVEL:SHIPPED |
| ------------ | --- | --- | --- | --- | --- | ---- | --- | ------------------- |

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |     |     |     |     | TheRuleLanguage |
| -------- | ----------------------------- | --- | --- | --- | --- | --------------- |
Rulesets fromthegrader arealwayswell-formed: exactlythesefields, validvalues, at most 5 levels of nesting,
andtextsthatfollowSection1.7. Youneverneedtovalidatearuleset. Arulemay,onpurpose,mentionsomething
thekeywordtabledoesnotdefine.
| 1.2 Ruleset | and rule fields |              |                               |     |     |     |
| ----------- | --------------- | ------------ | ----------------------------- | --- | --- | --- |
| Field       | Type            | Meaning      |                               |     |     |     |
| version     | string          | Rulesetname. | Foryourlogsonly.              |     |     |     |
| default     | object          | {decision,   | reason}usedwhennorulematches. |     |     |     |
id string Uniquewithintheruleset. Echoedinmatched_rules. Nevermentioned
inatext.
priority integer Lowerisevaluatedfirst. Tiesarebrokenbyidinascendingcode-
pointorder.
| enabled | boolean | false: theruleisskippedcompletely. |     |     |     |     |
| ------- | ------- | ---------------------------------- | --- | --- | --- | --- |
text English Thewholerule,saidinwords: itscondition,itsoutcomeandwhetherto
stop.
Whatthetextsays:
| Part | Type      | Meaning                              |     |     |     |     |
| ---- | --------- | ------------------------------------ | --- | --- | --- | --- |
| when | condition | Whentherulematches(Sections1.3–1.5). |     |     |     |     |
enum APPROVE,HOLDorDECLINE.
then.decision
| then.reason | enum    | Afraudfamily(ProblemStatement |     |                    | §8.3)orNONE. |     |
| ----------- | ------- | ----------------------------- | --- | ------------------ | ------------ | --- |
| then.freeze | boolean | OnlyonDECLINErules.           |     | Notsaidmeansfalse. |              |     |
stop boolean Ifthisrulematches,nolaterruleisevaluated. Astoprulethatdoesnot
|     |     | matchhasnoeffect. |     | Alwayssaid. |     |     |
| --- | --- | ----------------- | --- | ----------- | --- | --- |
1.3 Conditions
| Form |     | Truewhen |     |     |     |     |
| ---- | --- | -------- | --- | --- | --- | --- |
{"fact": f, "op": o, "value": Thecomparisonoffactfwithvbyoperatoroistrue(Section1.4).
v}
| {"all": | [c1, c2, …]} | Everychildistrue. |     | Anemptyallistrue. |     |     |
| ------- | ------------ | ----------------- | --- | ----------------- | --- | --- |
{"any": [c1, c2, …]} Atleastonechildistrue. Anemptyanyisfalse.
Thechildisfalse.
| {"not": | c}  |     |     |     |     |     |
| ------- | --- | --- | --- | --- | --- | --- |
Everyconditionisexactlytrueorfalse. Thereisnothirdvalueandnothingeverraisesanerror.
| RULELANGUAGE |     |     | 4/16 |     |     | WANTEDLEVEL:SHIPPED |
| ------------ | --- | --- | ---- | --- | --- | ------------------- |

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |     |     | TheRuleLanguage |
| -------- | ----------------------------- | --- | --- | --------------- |
1.4 Operators
| Operator | value |     | Truewhen |     |
| -------- | ----- | --- | -------- | --- |
eq,neq sameJSONtype Equal/notequal. Stringsarecomparedexactly: case-sensitive,
asthefact notrimming.
gt,gte,lt,lte integer Numericcomparison. Thefactmustbeanumber.
in,not_in array Thefactequalsone/noneoftheelements. Anemptyarray: in
isfalse,not_inistrue.
contains_any arrayofstrings AfterUnicodeNFCnormalizationandlower-casingofboth
sides,thefactcontainsatleastoneelementasasubstring. An
emptyarrayisfalse.
| is_missing | ignored |     | Thefactismissingornull. |     |
| ---------- | ------- | --- | ----------------------- | --- |
(cid:70)
WANTED|MISSINGFACTSANDTYPEMISMATCHES
Foreveryoperatorexceptis_missing,theleafisfalseifthefactismissing,null,orofatypetheoperator
orvaluedoesnotaccept. Thisincludesneqandnot_in. Asurroundingnotthenturnsthatfalseintotrue,
andthatisintended. Anythingthekeywordtabledoesnotdefinecountsasmissing. Afactthatdoesnot
applytotheevent(forexamplethemerchant’scategoryonaTRANSFER)ismissing.
Types are strict. JSON has strings, numbers and booleans, and booleans are not numbers. So a rule that
says“whetherthepayeeisnewequalsthenumber1”nevermatches,evenwhenthepayeeisnew:
| { "fact": | "counterparty.is_new", | "op": "eq", | "value": 1 } |     |
| --------- | ---------------------- | ----------- | ------------ | --- |
Ininandnot_in,anelementofadifferenttypeneverequalsthefact. contains_anyonafactthatisnotastring
isfalse,andanempty-stringelementmatchesanypresentstring. Everynumberinarulesetandeverynumeric
factisawholenumberandmayexceed32bits.
1.5 Facts
Aleaf’sfactisakeywordofthetable(Section2),ofoneofthreekinds. Anythingelsecountsasmissing.
| (cid:73) 1. Eventfields: | event.<path> |     |     |     |
| ------------------------ | ------------ | --- | --- | --- |
Anyfieldofthecurrenteventbyitsdottedpath: event.amount,event.rail,event.memo,event.customer.segment,
event.merchant.country,event.success,andsoon. Apaththatisabsentinthisevent,orwhosevalueisnull,
ismissing. Anemptystring""ispresent. Arrayelementscannotbeaddressed.
(cid:73) 2. Built-infacts
| Fact            |     |     | Type Value                                 |     |
| --------------- | --- | --- | ------------------------------------------ | --- |
| account.balance |     |     | integer Whatthecustomercouldstillspendfrom |     |
account_idjustbeforethisevent. Money-out
eventsonly.
| txn.hour |     |     | integer ThehouraclockinDhakashowedwhenthe |     |
| -------- | --- | --- | ----------------------------------------- | --- |
eventhappened,0–23. Money-outeventsonly.
txn.geo_is_home boolean geoisexactlycustomer.home_geo. Money-out
eventsthatcarryageo;missingontheothers.
| RULELANGUAGE |     |     | 5/16 | WANTEDLEVEL:SHIPPED |
| ------------ | --- | --- | ---- | ------------------- |

BYTECITY | AIHackathon·RUETCSEFest2K27 TheRuleLanguage
Fact Type Value
txn.amount_pct_of_monthly_avg integer (cid:98)amount × 100/max(1,avg_monthly_out)(cid:99).
Money-outeventsonly.
counterparty.is_new boolean first_seenisnull. TRANSFERonly.
counterparty.first_seen_days integer Howmanydaysago,countedonacalendarin
Dhaka,thecustomerfirstpaidthispayee. Miss-
ingiffirst_seenisnull. TRANSFERonly.
counterparty.confirmed_fraud boolean Thebank’sanalystshaveconfirmedthispayee
asafraudster(ProblemStatement §10.4).
TRANSFERonly.
counterparty.mins_since_beneficiary_add integer Fullminutesthathadpassed,when
thiseventhappened,sincethiscus-
tomerlastaddedthispayeeasabenefi-
ciary(beneficiary.account_idequalto
counterparty.account_id). Missingifnever.
TRANSFERonly.
(cid:73)
3. Features: f.<name>
Avaluecomputedfromthenight’shistory,suchasacount,asumor“minutessince”. Everyfeatureisakeyword
ofthetable,andarulereadsitlikeanyotherfact(Section1.6).
1.6 Features
Thekeywordtable(Section2)defineseveryfeatureofthecontest. Eachdefinitionsays:
whatiscountedormeasured,andwhicheventtypescount;
thefilter,ifany,andthekeythatissharedwiththecurrentevent;
thewindowinminutes,andwhetherthecurrenteventcounts;
thevaluewhennothingcounts.
Therearenootherfeatures,andarulesetcannotdeclareitsown.
Howafeatureiscomputed
1. Historyiseveryvalid,non-duplicateeventalreadyprocessedinthisnight,inseqorder,whateverdecision
itgot. Eventsyouneverprocessed(lost,invalid,duplicates)arenotinit. “Earlier”inthetablemeans: inthe
history.
2. Afeatureseeseverythingthatalreadyhappenedtonight,includingeventsfrombeforetheRULES_UPDATE
whoserulefirstreadsit,andwhateverrulesetwaslivewhentheyarrived. Decisionsyoualreadymadenever
change.
3. Apasteventcountsonlyifithasthesamevalueasthecurrenteventatthefeature’skey(thesameaccount,
customer, card, deviceorpayeeaccount). Ifthecurrenteventhasnovaluethere, thefeatureismissing. A
pasteventwithnovaluetherenevercounts.
4. “IntheW minutesbeforethisevent(bothendsofthewindowincluded)”meansitstsliesin[t−W, t],where
tisthisevent’sts. Minutes“since”arewholeminutes,roundeddown.
5. Arulethatmentionssomethingthetabledoesnotdefine(ariskscore,acountoverawindowthetabledoesn’t
have)readsamissingfact. Nevercomputeityourself.
6. Featuresareonlycomputedforeventsthatreachtheruleengine(step4ofProblemStatement §10.2).
RULELANGUAGE 6/16 WANTEDLEVEL:SHIPPED

BYTECITY | AIHackathon·RUETCSEFest2K27 TheRuleLanguage
STREETTIP|THEDESK'SNOTES
The reason codes and memos may suggest what a rule is for. That is context; the text decides. Where
thetwoseemtodiffer,enforcethetextexactly,evenwhenitlookslikeamistake. Addingfraudchecksof
yourown,howeversensible,makesyouranswerswrong.
1.7 How the desk speaks
Thewordingisfree,anditchangesfromruletoruleandfromonerulesettothenext: thesamerulemaybesaid
differently after an update, outcome first or last, in one sentence or two. Only the meaning is fixed. The desk
alwayskeepstheseconventions:
What Howitissaid
Names Neveracodename(nofact,feature,fieldorevent-typekeyword,noruleid). Every-
thingisnamedbyitsmeaning,withenoughdetailthatexactlyonekeywordofthe
tablefits: “thenumberofoutgoingpayments(transfers,MFScash-outs,cardpay-
mentsorbillpayments)fromthesameaccountinthe10minutesbeforethisone”is
f.out_count_10m. Outgoingpaymentsarealwayssaidwiththeirfourkinds.
Numbers Indigits,exactlyasintherule: 50000,60,-5. Neverspelledout,rounded,abbrevi-
ated(50k,“anhour”)orwithseparators. “Taka”or“minutes”mayfollow.
Opentextvalues Memowords,names,places,merchantandbillercategories,resetmethods: indou-
blequotes,exactly,withcase,spacingandBanglakept: "Cash","GROCERY".
Publishedenumval- Rails,segments,agebands,entrymodes,verdictsmaybesaidinplainwordsthat
ues fitexactlyonevalue: “sentbyRTGS”,“elderlycustomers”,“aged60ormore”for
"60+".
Types Booleansaretrue/false;nullisnull. Whenavalue’stypediffersfromwhatthe
factholds,thetypeisnamed: “thenumber1”,“thestring"7000"”.
Boundaries gte: “X ormore”,“atleastX”. lte: “X orless”,“nomorethanX”. gt: “morethan
X”. lt: “lessthanX”. Never“over”,“under”,“above”,“below”,“upto”,“within”,“be-
tween”,“around”,“about”,oranythingvague.
Notandmissing neq: “isnotequalto”,“issomethingotherthan”. not: “itisnotthecasethat…”,said
onceoverthewholegroupitcovers. is_missing: “ismissingornull”. “Unless”is
neverused.
Lists Everyelement,inorder: “isoneof”,“isnoneof”,alsoforalistofoneelement(“is
noneofthese: "BD"”);“isnotequalto”isonlyeverneq. contains_any: “contains
anyofthese,ignoringcase: …”. Anemptylistorgroupissaidasone,withwhatit
gives: “oneofanemptylistofvalues,whichisnevertrue”,“allofanemptylistof
conditionsaremet,whichisalwaystrue”.
Grouping Neverabare“AandBorC”.Nestedall/anyaresaidas“both…and…”,“either
…or…”,“allofthese: …”,“anyoneofthese: …”,oraspokenlist(“threethings:
…”).
Nothingextra Everypartoftheconditionissaid,andnothingelse: nopurpose(“thisoneisabout
SIMswaps”),noextracondition.
Theoutcomeisalwayssaidcompletely,once,withthesewords(theformmayvary,nevertheword):
RULELANGUAGE 7/16 WANTEDLEVEL:SHIPPED

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |     |       |     |     |     |     |     |     | TheRuleLanguage |
| -------- | ----------------------------- | --- | ----- | --- | --- | --- | --- | --- | --- | --------------- |
| Part     |                               |     | Words |     |     |     |     |     |     |                 |
Decision approveit·holdit(fortheanalysts)·declineit. Saidevenwhenitequalsthedefault.
Reason “asanaccounttakeover”,“asmuleactivity”,“asasocialengineeringscam”,“as
cardtesting”,“asadormantreactivation”;NONE:“withnofraudreason”.
| Freeze |     |     | true: | “andfreezetheaccount”. |     |     | Otherwisenothingissaid. |     |     |     |
| ------ | --- | --- | ----- | ---------------------- | --- | --- | ----------------------- | --- | --- | --- |
Stop true: “anddon’tcheckanyfurtherrules”. false: “andkeepcheckingtherest”. Al-
wayssaid.
Thewords“stop”,“block”,“reject”,“flag”and“allow”areneverusedforanoutcome.
| Example(Night0,P-03). |            |               | TherulesetofSESSION_START(seq1): |            |                |        |     |     |     |     |
| --------------------- | ---------- | ------------- | -------------------------------- | ---------- | -------------- | ------ | --- | --- | --- | --- |
|                       | "rules": { |               |                                  |            |                |        |     |     |     |     |
|                       | "version": | "R-1",        |                                  |            |                |        |     |     |     |     |
|                       | "default": | { "decision": |                                  | "APPROVE", | "reason":      | "NONE" | },  |     |     |     |
|                       | "rules":   | [             |                                  |            |                |        |     |     |     |     |
|                       | { "id":    | "R-ATO-02",   | "priority":                      |            | 10, "enabled": | true,  |     |     |     |     |
"text": "If the customer's SIM was swapped 60 minutes ago or less, and it's a transfer to a payee they have
never paid before, and on top of both of those either the amount is 50000 Taka or more or the account has already
sent 1 or more outgoing payments (transfers, MFS cash-outs, card payments or bill payments) in the 10 minutes
before this one, then decline it as an account takeover, freeze the account, and don't check any further rules." }
] }
The RULES_UPDATE at seq 5 is a complete new ruleset. The same rule is said again in other words, and a new
rulereadsfailedloginsinthelast45minutes,afeaturenoearlierruleread. Itstillcountseveryfailedloginofthe
nightsofar:
|     | { "session_id":                    | "S-014",      | "seq":      | 5,         | "type":        | "RULES_UPDATE", |                              |     |     |     |
| --- | ---------------------------------- | ------------- | ----------- | ---------- | -------------- | --------------- | ---------------------------- | --- | --- | --- |
|     | "ts": "2026-12-10T23:10:00+06:00", |               |             |            | "received_at": |                 | "2026-12-10T23:10:00+06:00", |     |     |     |
|     | "rules":                           | {             |             |            |                |                 |                              |     |     |     |
|     | "version":                         | "R-2",        |             |            |                |                 |                              |     |     |     |
|     | "default":                         | { "decision": |             | "APPROVE", | "reason":      | "NONE"          | },                           |     |     |     |
|     | "rules":                           | [             |             |            |                |                 |                              |     |     |     |
|     | { "id":                            | "R-ATO-02",   | "priority": |            | 10, "enabled": |                 | true,                        |     |     |     |
"text": "Decline it as an account takeover and freeze the account when three things come together: the
customer's latest SIM swap was 60 minutes ago or less, it's a transfer to a payee this customer has never paid
before, and either the amount is at least 50000 Taka or this account already made at least 1 outgoing payment (a
transfer, MFS cash-out, card payment or bill payment) in the 10 minutes before this one. Once that matches, don't
|     | check any | further     | rules."     | },  |                |     |       |     |     |     |
| --- | --------- | ----------- | ----------- | --- | -------------- | --- | ----- | --- | --- | --- |
|     | { "id":   | "R-ATO-03", | "priority": |     | 20, "enabled": |     | true, |     |     |     |
"text": "If the customer has failed to log in 2 or more times in the 45 minutes before this event, and their
SIM was swapped 60 minutes ago or less, hold it for the analysts as an account takeover, and keep checking the
|     | rest." } | ] } } |     |     |     |     |     |     |     |     |
| --- | -------- | ----- | --- | --- | --- | --- | --- | --- | --- | --- |
ThecorrectansweristheplainACK.Inthelanguageofthissection,thetworulesofR-2are:
[
|              | { "id":   | "R-ATO-02",              |           |                    |           |                     |          |                    |         |                     |
| ------------ | --------- | ------------------------ | --------- | ------------------ | --------- | ------------------- | -------- | ------------------ | ------- | ------------------- |
|              | "when":   | { "all":                 | [         |                    |           |                     |          |                    |         |                     |
|              | { "fact": | "f.mins_since_sim_swap", |           |                    |           | "op": "lte",        | "value": | 60 },              |         |                     |
|              | { "fact": | "counterparty.is_new",   |           |                    | "op":     | "eq",               | "value": | true },            |         |                     |
|              | { "any":  | [                        | { "fact": | "event.amount",    |           | "op": "gte",        | "value": | 50000 },           |         |                     |
|              |           |                          | { "fact": | "f.out_count_10m", |           | "op":               | "gte",   | "value": 1 } ] } ] | },      |                     |
|              | "then":   | { "decision":            |           | "DECLINE",         | "reason": | "ACCOUNT_TAKEOVER", |          | "freeze":          | true }, |                     |
|              | "stop":   | true                     | },        |                    |           |                     |          |                    |         |                     |
|              | { "id":   | "R-ATO-03",              |           |                    |           |                     |          |                    |         |                     |
|              | "when":   | { "all":                 | [         |                    |           |                     |          |                    |         |                     |
|              | { "fact": | "f.failed_logins_45m",   |           |                    | "op":     | "gte",              | "value": | 2 },               |         |                     |
|              | { "fact": | "f.mins_since_sim_swap", |           |                    |           | "op": "lte",        | "value": | 60 } ] },          |         |                     |
|              | "then":   | { "decision":            |           | "HOLD",            | "reason": | "ACCOUNT_TAKEOVER"  |          | },                 |         |                     |
|              | "stop":   | false                    | } ]       |                    |           |                     |          |                    |         |                     |
| RULELANGUAGE |           |                          |           |                    |           |                     | 8/16     |                    |         | WANTEDLEVEL:SHIPPED |

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |        |              |     | KeywordTable |
| -------- | ----------------------------- | ------ | ------------ | --- | ------------ |
| 1.8 When | a ruleset                     | cannot | be compiled: | 422 |              |
Success. AnswertheplainACKofProblemStatement §8. Howyourepresentthecompiledrulesinsideyour
serviceisuptoyou;onlytheanswerstheyproducearegraded.
Failure. Ifyoucannotcompilearuleset,answer422 {"error":"COMPILATION_FAILED"}. Theeventstilltakes
its seq’s turn, and a duplicate of it gets the same 422. After a failed SESSION_START the night exists with its
configandaccountsbutnorules: everyeventthatreachestheruleenginegetstheruleset’sdefault. After
afailedRULES_UPDATEthepreviousrulesetstaysinforce.
What it costs. The expected answer is always the ACK, so a 422 fails that event’s checks, and every later
answer is graded against the correct rules. A wrong or missing translation therefore costs marks through
wrongdecisionsandwrongfacts,oneveryeventittouches.
Compilingcountstowardsthe8-secondlimitofthatrequest.
| 02  | KEYWORD | TABLE |     |     |     |
| --- | ------- | ----- | --- | --- | --- |
Every keyword a rule can use, and what it means. Link each phrase of a rule’s text to one row, and use the
keywordinyourcompiledruleandinfacts. Arulecanonlyusewhatthistabledefines(Section1.6,item5).
Event types
| Keyword |     | Plainname |     | Meaning                                       |     |
| ------- | --- | --------- | --- | --------------------------------------------- | --- |
| LOGIN   |     | login     |     | Thecustomertriedtologin,onadevice,fromaplace; |     |
successsayswhetheritworked.
DEVICE_CHANGE devicechange Thecustomermovedtheaccountfromanolddevicetoa
newone.
| SIM_SWAP |     | SIMswap |     | Thecustomer’sSIMcardwasreplaced. |     |
| -------- | --- | ------- | --- | -------------------------------- | --- |
PASSWORD_RESET passwordreset Thecustomer’spasswordwasreset,byamethodsuchas
SMS_OTPorCALL_CENTER.
BENEFICIARY_ADD beneficiaryadd Thecustomersavedanewpayee(beneficiary).
TRANSFER transfer Moneysentfromthecustomer’saccounttoapayeeac-
count,atthisbankoranother,overarail.
MFS_CASHOUT MFScash-out Cashtakenoutofthecustomer’saccountthroughamobile
financialservicesagent.
CARD_TXN cardpayment Apaymentwiththecustomer’scardatamerchant,online
oratapointofsale.
BILL_PAY billpayment Abillpaidfromthecustomer’saccount(electricity,gas,...).
|     |     | salarycredit |     | Salarypaidintothecustomer’saccount. |     |
| --- | --- | ------------ | --- | ----------------------------------- | --- |
SALARY_CREDIT
REMITTANCE_IN incomingremit- Moneysentintothecustomer’saccountfromabroad.
tance
ANALYST_VERDICT analystverdict Thebank’sanalysts’verdict(FRAUDorLEGIT)onanear-
lierevent.
| RULELANGUAGE |     |     |     | 9/16 | WANTEDLEVEL:SHIPPED |
| ------------ | --- | --- | --- | ---- | ------------------- |

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |     |     |     | KeywordTable |
| -------- | ----------------------------- | --- | --- | --- | ------------ |
Event fields
Readfromthecurrentevent. Afieldtheeventdoesnothaveismissing.
| Keyword    |     | Meaning                               |     |     |     |
| ---------- | --- | ------------------------------------- | --- | --- | --- |
| event.type |     | Theeventtype,oneoftheeventtypesabove. |     |     |     |
TheamountinwholeTaka(moneyevents).
event.amount
event.account_id Thecustomer’sownaccountatthebank(moneyevents).
| event.customer.id |     | Thecustomer. |     |     |     |
| ----------------- | --- | ------------ | --- | --- | --- |
event.customer.segment Thecustomer’ssegment: STUDENT,SALARIED,BUSINESS,EL-
DERLY,EXPAT_FAMILYorGENERAL.
event.customer.age_band Thecustomer’sageband: 18-25,26-35,36-45,46-59or60+.
event.customer.account_age_days Dayssincethecustomer’saccountwasopened.
event.customer.last_active_days Dayssincethecustomerwaslastactivebeforetonight.
event.customer.avg_monthly_out Thecustomer’saveragemonthlyoutgoingamountinTaka.
Thecustomer’susualcityordistrict.
event.customer.home_geo
| event.geo       |     | Wherethiseventwasmade(transfer,MFScash-out,login). |                            |     |     |
| --------------- | --- | -------------------------------------------------- | -------------------------- | --- | --- |
| event.device_id |     | Thedeviceused(transfer,login,passwordreset).       |                            |     |     |
| event.rail      |     | Thetransferrail:                                   | NPSB,BEFTN,RTGSorINTERNAL. |     |     |
event.memo FreetextthecustomerwroteonatransferorMFScash-out;maybe
absentornull.
| event.counterparty.account_id |     | Thepayee’saccount(transfer). |     |     |     |
| ----------------------------- | --- | ---------------------------- | --- | --- | --- |
| event.counterparty.bank       |     | Thepayee’sbank(transfer).    |     |     |     |
| event.counterparty.name       |     | Thepayee’sname(transfer).    |     |     |     |
event.counterparty.first_seen Thedatethiscustomerfirstpaidthispayee,ornullifnever(trans-
fer).
| event.agent_id    |     | TheMFSagentwhopaidthecashout. |     |     |     |
| ----------------- | --- | ----------------------------- | --- | --- | --- |
| event.card_id     |     | Thecardused(cardpayment).     |     |     |     |
| event.merchant.id |     | Themerchant(cardpayment).     |     |     |     |
event.merchant.category Whatthemerchantsells,e.g. GROCERY(cardpayment).
event.merchant.country Themerchant’scountry,e.g. BD(cardpayment).
| event.entry_mode |     | Howthecardwasused: |     | ONLINEorPOS. |     |
| ---------------- | --- | ------------------ | --- | ------------ | --- |
event.biller_category Whatkindofbill,e.g. ELECTRICITY(billpayment).
| event.source |     | Whopaidthesalary(salarycredit). |     |     |     |
| ------------ | --- | ------------------------------- | --- | --- | --- |
event.source_country Wheretheremittancecamefrom(incomingremittance).
| event.success       |     | Whethertheloginworked(login).           |     |     |     |
| ------------------- | --- | --------------------------------------- | --- | --- | --- |
| event.old_device_id |     | Thedevicebeforethechange(devicechange). |     |     |     |
| event.new_device_id |     | Thedeviceafterthechange(devicechange).  |     |     |     |
event.method Howthepasswordwasreset,e.g. SMS_OTPorCALL_CENTER
(passwordreset).
Theaccountsavedasapayee(beneficiaryadd).
event.beneficiary.account_id
| event.beneficiary.bank |     | Thesavedpayee’sbank(beneficiaryadd). |       |     |                     |
| ---------------------- | --- | ------------------------------------ | ----- | --- | ------------------- |
| event.beneficiary.name |     | Thesavedpayee’sname(beneficiaryadd). |       |     |                     |
| RULELANGUAGE           |     |                                      | 10/16 |     | WANTEDLEVEL:SHIPPED |

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |         |     |     |     |     | KeywordTable |
| -------- | ----------------------------- | ------- | --- | --- | --- | --- | ------------ |
| Keyword  |                               | Meaning |     |     |     |     |              |
event.ref_seq Theseqoftheearliereventtheverdictisabout(analystverdict).
| event.verdict |       | FRAUDorLEGIT(analystverdict). |         |     |     |     |     |
| ------------- | ----- | ----------------------------- | ------- | --- | --- | --- | --- |
| Built-in      | facts |                               |         |     |     |     |     |
| Keyword       |       |                               | Meaning |     |     |     |     |
Whatthecustomercouldstillspendfromaccount_idjust
account.balance
|     |     |     | beforethisevent. | Money-outeventsonly. |     |     |     |
| --- | --- | --- | ---------------- | -------------------- | --- | --- | --- |
ThehouraclockinDhakashowedwhentheeventhap-
txn.hour
|     |     |     | pened,0-23.                           | Money-outeventsonly. |     |           |     |
| --- | --- | --- | ------------------------------------- | -------------------- | --- | --------- | --- |
|     |     |     | Whethergeoisexactlycustomer.home_geo. |                      |     | Money-out |     |
txn.geo_is_home
eventsthatcarryageo;missingontheothers.
|     |     |     | floor(amountx100/max(1,avg_monthly_out)). |     |     |     | Money-out |
| --- | --- | --- | ----------------------------------------- | --- | --- | --- | --------- |
txn.amount_pct_of_monthly_avg
eventsonly.
Whetherthisisatransfertoapayeethiscustomerhasnever
counterparty.is_new
|     |     |     | paidbefore: | first_seenisnull. | Transfersonly;missingon |     |     |
| --- | --- | --- | ----------- | ----------------- | ----------------------- | --- | --- |
everyotherevent.
counterparty.first_seen_days Howmanydaysago,countedonacalendarinDhaka,the
|     |     |     | customerfirstpaidthispayee. |     | Missingiffirst_seenisnull. |     |     |
| --- | --- | --- | --------------------------- | --- | -------------------------- | --- | --- |
Transfersonly.
counterparty.confirmed_fraud Whetherthebank’sanalystshaveconfirmedthispayeeasa
|     |     |     | fraudster(aFRAUDverdictonanearliertransfertoit). |     |     |     | Trans- |
| --- | --- | --- | ------------------------------------------------ | --- | --- | --- | ------ |
fersonly.
counterparty.mins_since_beneficiary_add Fullminutesthathadpassed,whenthiseventhap-
pened,sincethiscustomerlastaddedthispayee
asabeneficiary(beneficiary.account_idequalto
|     |     |     | counterparty.account_id). |     | Missingifnever. | Transfersonly. |     |
| --- | --- | --- | ------------------------- | --- | --------------- | -------------- | --- |
Features
A keyword with {N} stands for one feature per listed window: f.out_count_{N}m with N = 10 is the keyword
f.out_count_10m.
| Keyword |     | Meaning |     |     |     |     |     |
| ------- | --- | ------- | --- | --- | --- | --- | --- |
f.agents_90m Numberofdifferentvaluesofevent.agent_id(valuesofdifferenttypes
differ)amongtheearlierMFScash-outs(MFS_CASHOUT)ofthesameac-
count(account_id),whosetimeisinthe90minutesbeforethisevent
|     |     | (bothendsofthewindowincluded). |          |     | Thecurrenteventalsocountsifit |     |     |
| --- | --- | ------------------------------ | -------- | --- | ----------------------------- | --- | --- |
|     |     | qualifies.                     | 0ifnone. |     |                               |     |     |
f.bills_20m Numberofearlierbillpayments(BILL_PAY)ofthesameaccount
(account_id),whosetimeisinthe20minutesbeforethisevent(both
|     |     | endsofthewindowincluded). |     | Thecurrenteventdoesnotcount. |     |     | 0if |
| --- | --- | ------------------------- | --- | ---------------------------- | --- | --- | --- |
none.
f.card_30m Numberofearliercardpayments(CARD_TXN)ofthesamecard(card_id),
whosetimeisinthe30minutesbeforethisevent(bothendsofthewin-
|              |     | dowincluded). | Thecurrenteventdoesnotcount. |     |     | 0ifnone.            |     |
| ------------ | --- | ------------- | ---------------------------- | --- | --- | ------------------- | --- |
| RULELANGUAGE |     |               | 11/16                        |     |     | WANTEDLEVEL:SHIPPED |     |

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |         |     |     |     | KeywordTable |
| -------- | ----------------------------- | ------- | --- | --- | --- | ------------ |
| Keyword  |                               | Meaning |     |     |     |              |
f.card_cnt_5m Numberofearliercardpayments(CARD_TXN)ofthesamecard(card_id),
whosetimeisinthe5minutesbeforethisevent(bothendsofthewin-
|     |     | dowincluded). | Thecurrenteventdoesnotcount. |     | 0ifnone. |     |
| --- | --- | ------------- | ---------------------------- | --- | -------- | --- |
f.card_count_10m Numberofearliercardpayments(CARD_TXN)ofthesamecard(card_id),
whosetimeisinthe10minutesbeforethisevent(bothendsofthewin-
|     |     | dowincluded). | Thecurrenteventdoesnotcount. |     | 0ifnone. |     |
| --- | --- | ------------- | ---------------------------- | --- | -------- | --- |
f.card_max_120m Largestevent.amountamongtheearliercardpayments(CARD_TXN)of
thesamecard(card_id),whosetimeisinthe120minutesbeforethis
|     |     | event(bothendsofthewindowincluded). |                | Thecurrenteventalsocounts |     |     |
| --- | --- | ----------------------------------- | -------------- | ------------------------- | --- | --- |
|     |     | ifitqualifies.                      | Missingifnone. |                           |     |     |
f.card_max_30m Largestevent.amountamongtheearliercardpayments(CARD_TXN)of
thesamecard(card_id),whosetimeisinthe30minutesbeforethis
|     |     | event(bothendsofthewindowincluded). |     | Thecurrenteventdoesnot |     |     |
| --- | --- | ----------------------------------- | --- | ---------------------- | --- | --- |
count. Missingifnone.
f.card_txn_15m Numberofearliercardpayments(CARD_TXN)ofthesamecard(card_id),
whosetimeisinthe15minutesbeforethisevent(bothendsofthewin-
|     |     | dowincluded). | Thecurrenteventdoesnotcount. |     | 0ifnone. |     |
| --- | --- | ------------- | ---------------------------- | --- | -------- | --- |
NumberofearlierMFScash-outs(MFS_CASHOUT)ofthesamecustomer
f.cash_count_60m
(customer.id),whosetimeisinthe60minutesbeforethisevent(both
|     |     | endsofthewindowincluded). |     | Thecurrenteventdoesnotcount. |     | 0if |
| --- | --- | ------------------------- | --- | ---------------------------- | --- | --- |
none.
f.cash_max_45m Largestevent.amountamongtheearlierMFScash-outs(MFS_CASHOUT)
ofthesameaccount(account_id),whosetimeisinthe45minutesbe-
|     |     | forethisevent(bothendsofthewindowincluded). |                |     | Thecurrentevent |     |
| --- | --- | ------------------------------------------- | -------------- | --- | --------------- | --- |
|     |     | doesnotcount.                               | Missingifnone. |     |                 |     |
f.cashouts_10m NumberofearlierMFScash-outs(MFS_CASHOUT)ofthesameaccount
(account_id),whosetimeisinthe10minutesbeforethisevent(both
|     |     | endsofthewindowincluded). |     | Thecurrenteventdoesnotcount. |     | 0if |
| --- | --- | ------------------------- | --- | ---------------------------- | --- | --- |
none.
f.cp_senders_30m Numberofdifferentvaluesofevent.account_id(valuesofdifferent
typesdiffer)amongtheearliertransfers(TRANSFER)ofthesamepayee
account(counterparty.account_id),whosetimeisinthe30minutes
|     |     | beforethisevent(bothendsofthewindowincluded). |     |          | Thecurrentevent |     |
| --- | --- | --------------------------------------------- | --- | -------- | --------------- | --- |
|     |     | alsocountsifitqualifies.                      |     | 0ifnone. |                 |     |
Sumofevent.amountovertheearliertransfersorlogins(TRANSFER,
f.cust_amt_60m
LOGIN)ofthesamecustomer(customer.id),whosetimeisinthe60min-
utesbeforethisevent(bothendsofthewindowincluded);eventswithout
|     |     | event.amountareskipped. |     | Thecurrenteventdoesnotcount. |     | 0ifnone. |
| --- | --- | ----------------------- | --- | ---------------------------- | --- | -------- |
f.dev_big_60m NumberofearliertransfersorMFScash-outs(TRANSFER,MFS_CASHOUT)
ofthesamedevice(device_id)whoseevent.amountisatleast10000,
whosetimeisinthe60minutesbeforethisevent(bothendsofthewin-
|     |     | dowincluded). | Thecurrenteventdoesnotcount. |     | 0ifnone. |     |
| --- | --- | ------------- | ---------------------------- | --- | -------- | --- |
f.dev_fail_30m Numberofearlierlogins(LOGIN)ofthesamedevice(device_id)whose
event.successequalsfalse,whosetimeisinthe30minutesbeforethis
|     |     | event(bothendsofthewindowincluded). |     | Thecurrenteventdoesnot |     |     |
| --- | --- | ----------------------------------- | --- | ---------------------- | --- | --- |
count. 0ifnone.
| RULELANGUAGE |     |     | 12/16 |     | WANTEDLEVEL:SHIPPED |     |
| ------------ | --- | --- | ----- | --- | ------------------- | --- |

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |         |     |     | KeywordTable |
| -------- | ----------------------------- | ------- | --- | --- | ------------ |
| Keyword  |                               | Meaning |     |     |              |
f.dev_people_60m Numberofdifferentvaluesofevent.customer.id(valuesofdifferent
typesdiffer)amongtheearlierloginsortransfers(LOGIN,TRANSFER)of
thesamedevice(device_id),whosetimeisinthe60minutesbeforethis
event(bothendsofthewindowincluded). Thecurrenteventdoesnot
count. 0ifnone.
f.devices_60m Numberofdifferentvaluesofevent.device_id(valuesofdifferent
typesdiffer)amongtheearlierlogins(LOGIN)ofthesamecustomer
(customer.id),whosetimeisinthe60minutesbeforethisevent(both
|     |     | endsofthewindowincluded). |     | Thecurrenteventdoesnotcount. | 0if |
| --- | --- | ------------------------- | --- | ---------------------------- | --- |
none.
f.failed_25m Numberofearlierlogins(LOGIN)ofthesamecustomer(customer.id)
whoseevent.successequalsfalse,whosetimeisinthe25minutesbe-
|     |     | forethisevent(bothendsofthewindowincluded). |          | Thecurrentevent |     |
| --- | --- | ------------------------------------------- | -------- | --------------- | --- |
|     |     | doesnotcount.                               | 0ifnone. |                 |     |
f.failed_logins_{N}m Numberofearlierlogins(LOGIN)ofthesamecustomer(customer.id)
whoseevent.successequalsfalse,whosetimeisintheNminutesbe-
|     |     | forethisevent(bothendsofthewindowincluded). |          | Thecurrentevent                    |     |
| --- | --- | ------------------------------------------- | -------- | ---------------------------------- | --- |
|     |     | doesnotcount.                               | 0ifnone. | Nis20,30,45or60;nootherwindowisde- |     |
fined.
f.last_memo Theevent.memoofthelatestearliereventamongthetransfers
|     |     | (TRANSFER)ofthesameaccount(account_id). |     | Missingifthereisnone, |     |
| --- | --- | --------------------------------------- | --- | --------------------- | --- |
orifthateventhasnoevent.memo.
f.last_out_memo Theevent.memoofthelatestearliereventamongthetransfersorMFS
cash-outs(TRANSFER,MFS_CASHOUT)ofthesameaccount(account_id).
Missingifthereisnone,orifthateventhasnoevent.memo.
f.last_reset_method Theevent.methodofthelatestearliereventamongthepasswordresets
|     |     | (PASSWORD_RESET)ofthesamecustomer(customer.id). |     |     | Missingifthere |
| --- | --- | ----------------------------------------------- | --- | --- | -------------- |
isnone,orifthateventhasnoevent.method.
f.mins_since_device_change Wholeminutes,roundeddown,fromthelatestearliereventamongthe
devicechanges(DEVICE_CHANGE)ofthesamecustomer(customer.id)to
|     |     | thisevent. Missingifthereisnone. |     |     |     |
| --- | --- | -------------------------------- | --- | --- | --- |
f.mins_since_fail Wholeminutes,roundeddown,fromthelatestearliereventamong
thelogins(LOGIN)ofthesamecustomer(customer.id)whose
event.successequalsfalsetothisevent. Missingifthereisnone.
Wholeminutes,roundeddown,fromthelatestearliereventamong
f.mins_since_login
thelogins(LOGIN)ofthesamecustomer(customer.id)whose
event.successequalstruetothisevent. Missingifthereisnone.
f.mins_since_out Wholeminutes,roundeddown,fromthelatestearliereventamongthe
transfers,MFScash-outs,cardpaymentsorbillpayments(TRANSFER,
MFS_CASHOUT,CARD_TXN,BILL_PAY)ofthesameaccount(account_id)to
|     |     | thisevent. Missingifthereisnone. |     |     |     |
| --- | --- | -------------------------------- | --- | --- | --- |
f.mins_since_reset Wholeminutes,roundeddown,fromthelatestearliereventamongthe
passwordresets(PASSWORD_RESET)ofthesamecustomer(customer.id)
|     |     | tothisevent. | Missingifthereisnone. |     |     |
| --- | --- | ------------ | --------------------- | --- | --- |
f.mins_since_sim_swap Wholeminutes,roundeddown,fromthelatestearliereventamongthe
SIMswaps(SIM_SWAP)ofthesamecustomer(customer.id)tothisevent.
Missingifthereisnone.
| RULELANGUAGE |     |     | 13/16 |     | WANTEDLEVEL:SHIPPED |
| ------------ | --- | --- | ----- | --- | ------------------- |

| BYTECITY | | AIHackathon·RUETCSEFest2K27 |         |     |     | KeywordTable |
| -------- | ----------------------------- | ------- | --- | --- | ------------ |
| Keyword  |                               | Meaning |     |     |              |
f.new_device Theevent.new_device_idofthelatestearliereventamongthedevice
|     |     | changes(DEVICE_CHANGE)ofthesamecustomer(customer.id). |     |     | Missing |
| --- | --- | ----------------------------------------------------- | --- | --- | ------- |
ifthereisnone,orifthateventhasnoevent.new_device_id.
f.out_cnt_60m Numberofearliertransfers,MFScash-outs,cardpaymentsorbillpay-
ments(TRANSFER,MFS_CASHOUT,CARD_TXN,BILL_PAY)ofthesameaccount
(account_id),whosetimeisinthe60minutesbeforethisevent(both
|     |     | endsofthewindowincluded). |     | Thecurrenteventdoesnotcount. | 0if |
| --- | --- | ------------------------- | --- | ---------------------------- | --- |
none.
f.out_count_{N}m Numberofearliertransfers,MFScash-outs,cardpaymentsorbillpay-
ments(TRANSFER,MFS_CASHOUT,CARD_TXN,BILL_PAY)ofthesameac-
count(account_id),whosetimeisintheNminutesbeforethisevent
|     |     | (bothendsofthewindowincluded).                      |     | Thecurrenteventdoesnotcount. |     |
| --- | --- | --------------------------------------------------- | --- | ---------------------------- | --- |
|     |     | 0ifnone. Nis10,15,20,25or30;nootherwindowisdefined. |     |                              |     |
f.out_new_sum_90m Sumofevent.amountovertheearliertransfers(TRANSFER)ofthesame
account(account_id)whoseevent.counterparty.first_seenismissing
ornull,whosetimeisinthe90minutesbeforethisevent(bothendsof
|     |     | thewindowincluded);eventswithoutevent.amountareskipped. |     |          | The |
| --- | --- | ------------------------------------------------------- | --- | -------- | --- |
|     |     | currenteventdoesnotcount.                               |     | 0ifnone. |     |
f.out_sum_30m_inc Sumofevent.amountovertheearliertransfers,MFScash-outs,card
paymentsorbillpayments(TRANSFER,MFS_CASHOUT,CARD_TXN,BILL_PAY)
ofthesameaccount(account_id),whosetimeisinthe30minutes
beforethisevent(bothendsofthewindowincluded);eventswithout
|     |     | event.amountareskipped. |     | Thecurrenteventalsocountsifitqualifies. |     |
| --- | --- | ----------------------- | --- | --------------------------------------- | --- |
0ifnone.
f.out_sum_{N}m Sumofevent.amountovertheearliertransfers,MFScash-outs,card
paymentsorbillpayments(TRANSFER,MFS_CASHOUT,CARD_TXN,BILL_PAY)
ofthesameaccount(account_id),whosetimeisintheNminutes
beforethisevent(bothendsofthewindowincluded);eventswithout
|     |     | event.amountareskipped. |     | Thecurrenteventdoesnotcount. | 0ifnone. |
| --- | --- | ----------------------- | --- | ---------------------------- | -------- |
Nis15,30,60or90;nootherwindowisdefined.
f.payers_60m Numberofdifferentvaluesofevent.account_id(valuesofdifferent
typesdiffer)amongtheearliertransfers(TRANSFER)ofthesamepayee
account(counterparty.account_id),whosetimeisinthe60minutes
|     |     | beforethisevent(bothendsofthewindowincluded). |          |     | Thecurrentevent |
| --- | --- | --------------------------------------------- | -------- | --- | --------------- |
|     |     | doesnotcount.                                 | 0ifnone. |     |                 |
f.senders_15m Numberofdifferentvaluesofevent.account_id(valuesofdifferent
typesdiffer)amongtheearliertransfers(TRANSFER)ofthesamepayee
account(counterparty.account_id),whosetimeisinthe15minutes
|     |     | beforethisevent(bothendsofthewindowincluded). |          |     | Thecurrentevent |
| --- | --- | --------------------------------------------- | -------- | --- | --------------- |
|     |     | alsocountsifitqualifies.                      | 0ifnone. |     |                 |
f.senders_to_cp_60m Numberofdifferentvaluesofevent.account_id(valuesofdifferent
typesdiffer)amongtheearliertransfers(TRANSFER)ofthesamepayee
account(counterparty.account_id),whosetimeisinthe60minutes
|     |     | beforethisevent(bothendsofthewindowincluded). |          |     | Thecurrentevent |
| --- | --- | --------------------------------------------- | -------- | --- | --------------- |
|     |     | alsocountsifitqualifies.                      | 0ifnone. |     |                 |
f.small_card_10m Numberofearliercardpayments(CARD_TXN)ofthesamecard(card_id)
whoseevent.amountisatmost100,whosetimeisinthe10minutes
|              |     | beforethisevent(bothendsofthewindowincluded). |          |     | Thecurrentevent     |
| ------------ | --- | --------------------------------------------- | -------- | --- | ------------------- |
|              |     | doesnotcount.                                 | 0ifnone. |     |                     |
| RULELANGUAGE |     |                                               | 14/16    |     | WANTEDLEVEL:SHIPPED |

BYTECITY | AIHackathon·RUETCSEFest2K27 KeywordTable
Keyword Meaning
f.tr_max_60m Largestevent.amountamongtheearliertransfers(TRANSFER)ofthe
sameaccount(account_id),whosetimeisinthe60minutesbeforethis
event(bothendsofthewindowincluded). Thecurrenteventdoesnot
count. Missingifnone.
Outcome words
Keyword Saidas
APPROVE “approve”
HOLD “hold”
DECLINE “decline”
ACCOUNT_TAKEOVER “accounttakeover”
MULE_ACTIVITY “muleactivity”
SOCIAL_ENGINEERING_SCAM “socialengineeringscam”
CARD_TESTING “cardtesting”
DORMANT_REACTIVATION “dormantreactivation”
NONE “nofraudreason”
freeze “freezetheaccount”
stop “don’tcheckanyfurtherrules”
continue “keepcheckingtherest”
RULELANGUAGE 15/16 WANTEDLEVEL:SHIPPED

|     |     |     | RUET    | CSE | FEST | 2K27 | |   | AI HACKATHON |         |     |
| --- | --- | --- | ------- | --- | ---- | ---- | --- | ------------ | ------- | --- |
|     |     | SSS | EEE     | EEE | YYY  |      | OOO | UUU          | III NNN |     |
|     |     |     | BBB YYY | TTT | EEE  |      | CCC | III TTT      | YYY     |     |
(cid:70)(cid:70)(cid:70)(cid:70)(cid:70)
|           |          |     | WANTED | LEVEL:  |           | SHIPPED |       |          |     |              |
| --------- | -------- | --- | ------ | ------- | --------- | ------- | ----- | -------- | --- | ------------ |
|           |          |     | 1      | JANUARY | 2027      | ·       | RUET, | RAJSHAHI |     |              |
|           |          |     |        |         | PRESENTED |         | BY    |          |     |              |
|           |          |     |        | PUBALI  |           | BANK    |       | PLC      |     |              |
| TECHNICAL | PARTNERS |     |        |         | SILVER    | SPONSOR |       |          |     | CLUB PARTNER |
Poridhi.io · GOTMYHOST DynamicSolutionInnovatorsLtd. RUETComputingSociety
csefest.ruet.ac.bd/events/hackathon