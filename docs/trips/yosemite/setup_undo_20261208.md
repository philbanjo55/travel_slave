# Yosemite Winter 2027 setup (9 Dec 2026): undo list

Trip 9aafecb8-0444-4b9e-89f6-13070c54f350. Old stop values (name, day_id, position, duration, info, lat/lng) for every stop are in `stops_before.json` next to this file (copy taken before any change). SQL that was run: `sql1.sql` (subjects, vantages) and `sql2.sql` (accommodation, stops, pairs, settings). DEM: region `yosemite`.

## New rows (undo = remove them; remove pairs and settings before vantages, vantages before subjects)

- accommodations: a3c2d8ab-0d35-4bc9-b9e9-b77284f591c0 (Yosemite Valley Lodge, not booked)
- solver_stop_settings: one row per kept stop (14), stop_id = the kept stop ids below
- stop_sun_pairs: every pair on the 14 kept stops (40 rows; no pairs existed before on this trip)
- dem_regions + dem_region_rows: region 'yosemite' (108 rows x 221 cols), loaded by dem-region-load
- terrain_profiles: rows made by the scout_attach_terrain trigger for the new subject / vantage points (select by `id in (select terrain_profile_id from scout_vantages where id in <vantages>) or id in (select terrain_profile_id from scout_subjects where trip_id = '<trip>')`), plus their skyline cache rows
- drive legs fetched by solver-drive-matrix (shared table solver_drive_legs, keyed by spot pair)

### scout_subjects (trip_id = this trip)
- 74ff09c8-6e89-43ab-a3f2-855fe9d0b845  Bridalveil Fall
- 3fb5d852-2db2-45d1-aae2-439630d5335c  The Cascades
- 809eb4bf-b126-4caa-8a34-de0e661c5345  Cascade Creek below the Big Oak Flat Road bridge
- 71bdb438-0c33-4dca-a947-ab168fa4c27d  Yosemite Valley Chapel
- 3e42cc76-28c8-4a00-97ab-2f1e41dee39a  Clouds Rest (summit)
- 0750e434-0851-4076-ab52-90a4db3698a7  El Capitan (south-west face, the Nose)
- ec9e5290-5ab1-45cb-89b0-69c1c33f0724  El Capitan (summit)
- 7815be0f-8e8c-41be-9ab2-6e2a2e3a8ed4  Cook's Meadow elm
- 8763b92c-9db2-45e0-95c8-7fee2bfbf1f4  Three Brothers (Eagle Peak)
- 2a5f76a0-50b3-4932-a060-769203c1035d  Half Dome (summit)
- 3e64b937-440a-46cb-8f43-b5fd4a5b9567  Merced River at Happy Isles
- ebca61a1-d36c-403a-a3ee-36b3942b0d9b  Lower Yosemite Fall
- 75ac255a-1479-4572-856f-425004ee0b1c  Middle Cathedral Rock
- 482f514c-dde5-422f-b2e0-35334ebc45fb  Merced River gorge (down-canyon)
- 15c632d0-fe52-4249-a073-2a6e92322773  Royal Arches
- b3e20cbf-b199-43dd-b50d-e62d70e24b89  Upper Yosemite Fall
- 83ec649b-a6b1-49ba-8400-6f5e9b2973e5  Vernal Fall

### scout_vantages
- e9ae7e69-d3fb-45b3-b3ae-1b98653498a1  TV-A Main wall at the parking lot -> stop Tunnel View
- 15ae354a-a064-4c7f-ade8-1918a9abd3d1  TV-B Granite ledge above the lot -> stop Tunnel View
- 50bbb026-e9d8-4244-a513-668e29c9330b  RISE-A Road shoulder on the rise before the tunnel -> stop Roadside rise by the tunnel mouth
- 74e67ed0-a5ef-4466-9b27-2aee0142b1ee  INSP-A Inspiration Point, Pohono Trail -> stop Inspiration Point
- 06ba7eb2-d1b7-4b61-9796-6d55db803ee6  PER-A Pohono Trail first switchback, old trail west -> stop Tunnel lot perch
- c316c6f0-ec71-4e5e-9ac0-43df6a73abc4  OI-A Old Inspiration Point -> stop Old Inspiration Point
- 1a6142c1-e0ef-40d2-af64-6ac5b1108119  AP-A Artist Point, Old Wawona Road -> stop Artist Point
- 8cd67d20-c4a5-4c01-9d2e-5d825afe8837  VV-A Parking-lot shoreline -> stop Valley View (Gates of the Valley)
- c3a1c625-4d7d-4c28-b2f8-72699b16bb30  VV-B Downstream of the lot (El Capitan) -> stop Valley View (Gates of the Valley)
- 0742659a-332f-462a-b2ba-65f8f11cf028  VV-C Just upstream of the lot (Bridalveil) -> stop Valley View (Gates of the Valley)
- 947012e9-ec72-489c-90a3-62c132048bae  SB-A Bridge deck, halfway across -> stop Sentinel Bridge
- 4051ecc9-2b91-4a5a-a8c0-e65779f24b00  SB-B Riverbank downstream of the bridge -> stop Sentinel Bridge
- 0669a71e-6884-485f-b133-8e2552c117c3  CM-A North-west end of the meadow (elm) -> stop Cook's Meadow
- 6998cf40-58fa-4425-adff-dfc05cc0d33f  CM-B North edge of the meadow (oaks, Half Dome) -> stop Cook's Meadow
- 54dfc7be-dc48-4575-9613-344818001149  CM-C Boardwalk looking north (Yosemite Falls) -> stop Cook's Meadow
- b003f23a-21de-4437-b098-dead96d60572  CM-D South bank of the Merced (falls reflection) -> stop Cook's Meadow
- 79a73283-bb68-4a79-bd37-1c712874a206  CH-A Chapel grounds, close in -> stop Yosemite Valley Chapel
- b9d71822-8c0b-4420-a388-d330c39b8833  CH-B West side of the chapel, looking north -> stop Yosemite Valley Chapel
- 9951eb37-dc50-4671-bf1b-a1cd1f37f145  CH-C Across Southside Drive -> stop Yosemite Valley Chapel
- 94775c7a-18d1-4a5e-a894-42c68f76ce0c  HI-A Happy Isles footbridges -> stop Happy Isles and the Vernal Fall footbridge
- 4ebfced0-2aba-479a-9ff7-1a4bafcd1bcf  HI-B Vernal Fall footbridge -> stop Happy Isles and the Vernal Fall footbridge
- f2e48ec2-ceee-449e-add7-0a5a6cc632d0  CO-A Curry Village parking lot (orchard) -> stop Curry Village orchard
- 47f5eff8-29cd-4bc9-85ad-65e96d84bef2  ECM-A Northside Drive pullouts (El Capitan) -> stop El Capitan Meadow
- 777ebc0d-1f0f-4bf2-b792-105174c2e422  ECM-B Meadow looking south (Cathedral Rocks) -> stop El Capitan Meadow
- f2e5c7e3-6c18-40c7-b877-e7f279067b43  MBC-A Merced bank below Cathedral Rocks -> stop Merced River below Cathedral Rocks
- d8fc4d80-cd32-43b5-bb2f-312d9cf97781  ECR-A South bank above El Capitan Bridge -> stop El Capitan river reflections
- f12a7078-ad39-48e7-90f7-0e2a7ee7a8d8  ECR-B El Capitan Bridge railing -> stop El Capitan river reflections
- 7077a465-b6b5-41ea-9dca-d2bb5aab356e  ECR-C Cathedral Beach, west end -> stop El Capitan river reflections
- 7f7b3923-bd26-4d69-ba7a-4ed8c569bc07  ECR-D Tahiti Beach -> stop El Capitan river reflections
- b746eb92-e3e4-4c2e-afc8-c0828fae9ef5  BV-A Base viewpoint, end of the paved trail -> stop Bridalveil Fall, base viewpoint
- 873943ac-868c-409a-8e58-a2eb9dd4c847  CAS-A Big Oak Flat Road bridge over Cascade Creek -> stop Cascade Creek and The Cascades
- 9c371bc6-6ad0-4ba5-a41d-09f555820f89  CAS-B Viewing area on Hwy 140 at the base -> stop Cascade Creek and The Cascades
- 5c9c9cdf-a93d-4a71-8377-8abfaf209b1c  CAN-A Turnout just after the tunnels -> stop Merced canyon overlook, Big Oak Flat Road
- 6e696d61-6bb2-4400-9a6a-9b8089bab631  BOF-A Turnout past the Foresta turnoff -> stop Big Oak Flat Road overlook
- e69f4117-cf59-4757-affd-874fd4ce7383  LYF-A Lower Yosemite Fall viewing area -> stop Lower Yosemite Fall
- ea266dd2-499c-44aa-9c98-f994d69f4de6  SW-A Shoreline right of Swinging Bridge -> stop Swinging Bridge and Leidig Meadow
- 86dd731f-63af-40f4-98ce-a04432e45d61  SW-B Swinging Bridge deck -> stop Swinging Bridge and Leidig Meadow
- eb65cc3d-5f78-490f-81f6-dad95cd29b35  SW-C Leidig Meadow riverside (Half Dome) -> stop Swinging Bridge and Leidig Meadow
- 0c65cb8f-7495-4012-97e2-5d44c007b84e  AH-A West of the hotel, across the meadow -> stop Ahwahnee Meadow
- cdc1ae33-21ee-4da8-a599-ec81abcf2966  TB-A Top of Turtleback Dome -> stop Turtleback Dome

## Changed stops (old values)

- 8b361efa-5c13-4101-8c0e-3d81b743f165 (kept, 2027-03-03): name was 'Roadside rise by the tunnel mouth'; duration_minutes was 15 (now 270); info: old text = stops_before.json, new text = old + appended texts of the set-aside stops
- a7f3c5bf-ffad-4e1b-a04d-7aa601585a8d (kept, 2027-03-05): info: old text = stops_before.json, new text = old + appended texts of the set-aside stops
- 40278288-2a76-46f5-bc71-425e9359e52c (kept, 2027-03-05): name was 'Cook's Meadow'; duration_minutes was 60 (now 90); info: old text = stops_before.json, new text = old + appended texts of the set-aside stops
- d87cea13-c106-4415-a338-995aea97d03f (kept, 2027-03-05): name was 'Happy Isles and the Vernal Fall footbridge'; info: old text = stops_before.json, new text = old + appended texts of the set-aside stops
- 114173be-7195-47bd-a02c-3ab3f95c949b (kept, 2027-03-04): info: old text = stops_before.json, new text = old + appended texts of the set-aside stops
- 5c6bcfa8-9870-4205-a6a2-8370a74ec312 Turtleback Dome: lat, lng were null (now 37.71102, -119.70875)

## Set aside (day_id set to null; no solver_stop_settings row was ever made for them)

- 29f9d5a4-3caf-480c-9e6c-969d701c730f  'Tunnel View'  day_id was 40d2a6f5-4bd9-496f-9e0f-002b54f06b5d (2027-03-03), position 2
- c6f78083-b6ff-4af7-ab5c-64c5dccc2d81  'Inspiration Point'  day_id was 7739862a-3fca-47a4-a89c-58f8fdc4e8d4 (2027-03-04), position 1
- ba4417bc-9fb1-4d48-b865-38b1785945ed  'Tunnel lot perch'  day_id was 74d45140-200e-4f8e-af81-bd02f105674b (2027-03-06), position 1
- 797286e2-22e5-4269-b9ba-e685fe73e243  'Old Inspiration Point'  day_id was 74d45140-200e-4f8e-af81-bd02f105674b (2027-03-06), position 2
- cedac6df-aadc-4557-ab02-cfce229409f1  'Tunnel View under the stars (optional)'  day_id was 74d45140-200e-4f8e-af81-bd02f105674b (2027-03-06), position 4
- da00410a-d821-49e9-850f-1622b804544f  'Artist Point'  day_id was dbe17d1d-3453-4ed4-9787-fe6877c5c3cd (2027-03-07), position 1
- 3368439e-4b59-4eaa-b1b3-7bb1f9b387b1  'Tunnel View, last look (optional)'  day_id was dbe17d1d-3453-4ed4-9787-fe6877c5c3cd (2027-03-07), position 2
- b3d53d24-db50-4d6a-8db4-9d87a15c079b  'Valley View under the stars (optional)'  day_id was 675fd7e8-5922-4403-bf95-db529865f567 (2027-03-05), position 10
- 886ea61b-c76b-43e6-9663-9707da185c80  'Yosemite Valley Chapel'  day_id was 675fd7e8-5922-4403-bf95-db529865f567 (2027-03-05), position 3
- 3b77be01-f1a8-425b-b244-fe19685136df  'Sentinel Bridge'  day_id was 675fd7e8-5922-4403-bf95-db529865f567 (2027-03-05), position 9
- 68855ee6-8a73-4dd3-9053-1008827d4e35  'Curry Village orchard'  day_id was 675fd7e8-5922-4403-bf95-db529865f567 (2027-03-05), position 7
- 6e4a032c-4e08-475d-9795-1bfe4a725d3c  'Merced River below Cathedral Rocks'  day_id was 7739862a-3fca-47a4-a89c-58f8fdc4e8d4 (2027-03-04), position 4

## Positions renumbered (old -> new)

- 3f97489e-6a69-4be5-8aaa-1f480cf44443 'Back at Yosemite Valley Lodge' 2027-03-03: 3 -> 2
- e1451446-bffa-45ca-9f71-0921cdea78d3 'El Capitan river reflections' 2027-03-04: 2 -> 1
- 114173be-7195-47bd-a02c-3ab3f95c949b 'El Capitan Meadow' 2027-03-04: 3 -> 2
- e5bf01f2-5065-4337-8dc6-b87a8d227084 'Bridalveil Fall, base viewpoint' 2027-03-04: 5 -> 3
- 3b777d44-5ebc-46f0-9992-695b436f7144 'Cascade Creek and The Cascades' 2027-03-04: 6 -> 4
- 7302f447-acf4-4411-a105-d599067d6df2 'Merced canyon overlook, Big Oak Flat Road' 2027-03-04: 7 -> 5
- 09d72a4a-1eb6-451c-a2f8-e49eae4a6bcb 'Big Oak Flat Road overlook' 2027-03-04: 8 -> 6
- cbe8c6fe-6b4f-4926-b995-6b67db302e0b 'Back at Yosemite Valley Lodge' 2027-03-04: 9 -> 7
- c7d284a6-2d85-4189-b8be-af02fb36110f 'Lower Yosemite Fall' 2027-03-05: 4 -> 3
- 1c4fa6c6-0e0f-4ccf-bff8-b9a2d7ddac43 'Swinging Bridge and Leidig Meadow' 2027-03-05: 5 -> 4
- d87cea13-c106-4415-a338-995aea97d03f 'Happy Isles and the Vernal Fall footbridge' 2027-03-05: 6 -> 5
- 5375f246-8653-45a1-8b53-e75967fc3a47 'Ahwahnee Meadow' 2027-03-05: 8 -> 6
- 33ace180-58f3-4df5-be70-14f58de6a348 'Back at Yosemite Valley Lodge' 2027-03-05: 11 -> 7
- 5c6bcfa8-9870-4205-a6a2-8370a74ec312 'Turtleback Dome' 2027-03-06: 3 -> 1
- 1df831de-f162-4da3-bc87-04faa5b002ae 'Back at Yosemite Valley Lodge' 2027-03-06: 5 -> 2
- 67412c08-59d6-4125-81d3-346ee30f78d2 'FAT — Return car + fly home' 2027-03-07: 3 -> 1
