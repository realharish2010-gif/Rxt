# Places made from photos

The machine makes new ones every night from real 360-degree photos (photo_places.py writes this list, newest place first).
Before you choose a spot look at it: `<place>/spots.jpg` shows a place's spots from left to right.
A free radius of 0.4 m is a room full of furniture: the character stands there, and the camera hardly moves.

| Place | Type of place | Light | Spots: what is seen behind the character | Free radius |
|---|---|---|---|---|
| Underground station passage | train & metro stations, indoors | Indoors, cool daylight from skylight, warm fluorescent lamps | `subway_entrance/boards` Lit map boards and ticket machine on tiled wall | 1.3 m |
| Empty football stadium | race tracks & sports grounds, outdoors | Early morning, low warm sun, clear sky | `stadium_01/yellow` Yellow and blue seats under a steel roof; `stadium_01/yellow2` Yellow and orange stands, roof corner, pitch; `stadium_01/corner` Curved corner with red and yellow seating; `stadium_01/stands` Orange stands with tunnel entrances under dark roof | 1.3 m |
| Empty house living room | homes & hotel rooms, indoors | soft daylight indoors, warm wall lamps, dim corners | `lebombo/wall` sunlit wall, curtained window, lamps, striped floor shadows | 0.4 m |
| Warm timber restaurant | restaurants & cafés, indoors | warm, rustic, quiet daylight | `warm_restaurant/roof` timber roof, white brick arches, wicker chairs | 0.4 m |
| Shanghai Bund at night | banks & finance districts | night: grand, glowing old bank buildings, calm night | `shanghai_bund/towers` golden lit bank towers, green pyramid roof | 0.4 m |
| Cruise Ship Shore Excursions Desk | malls & markets, indoors | Bright indoor retail area with warm spotlights. | `royal_esplanade/counter` Shore excursions reception counter and seating area; `royal_esplanade/atrium` Cruise ship atrium with stairs and counter | 0.7 m |
| Airport terminal hall | airports & hangars, indoors | Daytime, soft natural light with warm interior lights | `rostock_laage_airport/hall` Open airport hall with check-in desks; `rostock_laage_airport/parts` Exhibited aircraft parts and arrivals sign | 1.3 m |
| Frozen lake in the Alps | mountains & hills, outdoors | clear spring day, snow on the lake, sunny | `lago_disola/mountains` frozen lake below wooded mountains; `lago_disola/lake` snowy peaks across the frozen lake | 0.7 m |
| Home decor shop | shops, indoors | elegant, bright, lived-in | `decor_shop/wall` dark metal wall, old suitcase, glass flower lamp | 0.4 m |
| Cosy cafe with brick walls | restaurants & cafés, indoors | daytime, soft white lamps, grey and brick walls | `comfy_cafe/corner` cafe corner with framed bird prints, a small table and blue chairs | 0.4 m |
| Cinema lobby with palms | cinemas & theatres, indoors | evening, blue neon light and white ceiling lamps | `cinema_lobby/foyer` long foyer with palms, blue curtains and green benches; `cinema_lobby/corner` waiting corner with green benches and tall palms | 0.7 m |
| Canary Wharf plaza | banks & finance districts | cool, modern, calm cloudy day | `canary_wharf/towers` glass bank towers above trees and a dark fence | 1.3 m |
| Autumn field | fields & farms, outdoors | Bright clear morning sun over green autumn field | `autumn_field/field` Green autumn field under clear blue sky; `autumn_field/field2` Green autumn field under clear blue sky; `autumn_field/field3` Green autumn field with low horizon; `autumn_field/field4` Green autumn field with distant tree line | 0.7 m |
| Lakeside meadow with log cabins | lakes & rivers, outdoors | summer afternoon, sun and white clouds | `resting_place/lake` lake with a tree and a small picnic roof; `resting_place/huts` picnic huts and a tree by the meadow; `resting_place/cabins` log cabins with green roofs under big clouds | 1.3 m |
| Potsdamer Platz, Berlin | city streets & squares, outdoors | grey autumn day, soft light, quiet | `potsdamer_platz/avenue` wide avenue with office blocks and a red path | 0.7 m |
| St Mark's Square, Venice | city streets & squares, outdoors | early morning, soft light after rain, nobody there | `piazza_san_marco/arcades` long arcades with red café chairs; `piazza_san_marco/clocktower` arcades and the old clock tower; `piazza_san_marco/palace` old palace and the brick bell tower | 1.3 m |
| Old ballroom with a painted ceiling | halls & ballrooms, indoors | soft daylight through tall windows, warm wood, worn gold | `mirrored_hall/windows` tall windows with sunlight on the floor; `mirrored_hall/hall` big hall with a gilded ceiling; `mirrored_hall/doors` old wooden doors and mirrors | 0.7 m |
| Desert road between rocky hills | deserts, outdoors | clear evening, low golden sun, long shadows | `goegap_road/hills` sunlit rocky hills behind yellow flowers; `goegap_road/mountain` dark mountain behind sunlit bushes; `goegap_road/horizon` long empty road to the horizon | 0.7 m |
| City square at night with a mosaic floor | parks & gardens, outdoors | night: night, wet ground, bright street lamps, dark clouds | `donkin_reserve/school` lit-up old school with a tower; `donkin_reserve/lawn` street lamps over a green lawn | 0.7 m |
| Park in Rome with umbrella pines | parks & gardens, outdoors | bright autumn afternoon, long shadows | `borghese_gardens/pines` gravel path into the pines; `borghese_gardens/lawn` tall umbrella pines on a lawn; `borghese_gardens/sun` dark trees against the low sun; `borghese_gardens/villa` old Roman villa beside the pines | 1.3 m |
