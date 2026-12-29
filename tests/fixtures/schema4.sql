BEGIN TRANSACTION;
CREATE TABLE attendance (
                day TEXT PRIMARY KEY, a INTEGER NOT NULL DEFAULT 1,
                b INTEGER NOT NULL DEFAULT 1, note TEXT NOT NULL DEFAULT '');
INSERT INTO "attendance" VALUES('2026-12-30',1,1,'Brot vorbereiten');
INSERT INTO "attendance" VALUES('2026-12-31',1,1,'Vorräte kontrollieren');
INSERT INTO "attendance" VALUES('2027-01-04',1,1,'Vorbereiten');
CREATE TABLE day_recipe (
                day TEXT NOT NULL REFERENCES attendance(day) ON DELETE CASCADE,
                recipe_id INTEGER NOT NULL REFERENCES recipe(id),
                position INTEGER NOT NULL CHECK(position>=0),
                shopping INTEGER NOT NULL DEFAULT 1 CHECK(shopping IN (0,1)),
                portions INTEGER CHECK(portions BETWEEN 1 AND 20),
                PRIMARY KEY(day,recipe_id), UNIQUE(day,position));
INSERT INTO "day_recipe" VALUES('2027-01-04',14,0,0,NULL);
CREATE TABLE day_reminder (
                day TEXT PRIMARY KEY REFERENCES attendance(day) ON DELETE CASCADE,
                time TEXT NOT NULL, days_before INTEGER NOT NULL, recipients TEXT NOT NULL,
                revision TEXT NOT NULL, sent TEXT NOT NULL DEFAULT '[]', attempts TEXT NOT NULL DEFAULT '{}');
INSERT INTO "day_reminder" VALUES('2027-01-04','18:00',1,'["a"]','b525cb6c840947b3a09566cafb0cb12f','[]','{}');
CREATE TABLE meal (
                day TEXT NOT NULL, slot TEXT NOT NULL,
                recipe_id INTEGER REFERENCES recipe(id), note TEXT NOT NULL DEFAULT '',
                locked INTEGER NOT NULL DEFAULT 0, portions INTEGER, kind TEXT NOT NULL DEFAULT 'meal' CHECK(kind IN ('meal','event')), title TEXT NOT NULL DEFAULT '', event_type TEXT NOT NULL DEFAULT '',
                PRIMARY KEY(day,slot));
INSERT INTO "meal" VALUES('2026-12-28','lunch',1,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2026-12-29','breakfast',2,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2026-12-29','lunch',3,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2026-12-29','dinner',4,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2026-12-30','breakfast',5,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2026-12-30','lunch',6,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2026-12-31','breakfast',7,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2026-12-31','lunch',8,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2026-12-31','dinner',9,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-01','breakfast',2,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-01','lunch',10,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-01','dinner',11,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-02','breakfast',2,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-02','lunch',10,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-02','dinner',12,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-03','breakfast',7,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-03','lunch',8,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-03','dinner',13,'',0,NULL,'meal','','');
INSERT INTO "meal" VALUES('2027-01-04','lunch',14,'Migration',0,3,'meal','','');
CREATE TABLE meal_attendance (
                day TEXT NOT NULL REFERENCES attendance(day) ON DELETE CASCADE,
                slot TEXT NOT NULL CHECK(slot IN ('breakfast','lunch','dinner')),
                a INTEGER CHECK(a IN (0,1)), b INTEGER CHECK(b IN (0,1)),
                PRIMARY KEY(day,slot));
CREATE TABLE meal_extra (
                day TEXT NOT NULL, slot TEXT NOT NULL,
                position INTEGER NOT NULL CHECK(position>=1),
                recipe_id INTEGER NOT NULL REFERENCES recipe(id),
                PRIMARY KEY(day,slot,position), UNIQUE(day,slot,recipe_id),
                FOREIGN KEY(day,slot) REFERENCES meal(day,slot) ON DELETE CASCADE);
CREATE TABLE meta (
                key TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT INTO "meta" VALUES('schema','4');
CREATE TABLE person (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, position INTEGER NOT NULL,
                active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
                notify TEXT NOT NULL DEFAULT '');
INSERT INTO "person" VALUES('a','Test A',0,1,'mobile_app_test_a');
INSERT INTO "person" VALUES('b','Test B',1,1,'');
INSERT INTO "person" VALUES('p_ed56c23bfb08','Test C',2,1,'');
CREATE TABLE person_attendance (
                day TEXT NOT NULL REFERENCES attendance(day) ON DELETE CASCADE,
                slot TEXT NOT NULL CHECK(slot IN ('day','breakfast','lunch','dinner')),
                person_id TEXT NOT NULL REFERENCES person(id),
                home INTEGER NOT NULL CHECK(home IN (0,1)),
                PRIMARY KEY(day,slot,person_id));
INSERT INTO "person_attendance" VALUES('2027-01-04','lunch','b',0);
CREATE TABLE recipe (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                categories TEXT NOT NULL, servings INTEGER NOT NULL DEFAULT 2,
                ingredients TEXT NOT NULL DEFAULT '[]', instructions TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL DEFAULT '', favorite INTEGER NOT NULL DEFAULT 0,
                archived INTEGER NOT NULL DEFAULT 0, calories REAL, photo TEXT NOT NULL DEFAULT '', season_mode TEXT NOT NULL DEFAULT 'auto', season_months TEXT NOT NULL DEFAULT '[]');
INSERT INTO "recipe" VALUES(1,'Pizza','["lunch"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(2,'Porridge','["breakfast"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(3,'Linseneintopf','["lunch"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(4,'Gemüseomelett','["dinner"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(5,'Vollkornbrot','["breakfast"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(6,'Ofenkartoffeln','["lunch"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(7,'Rührei','["breakfast"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(8,'Gemüsesuppe','["lunch"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(9,'Pasta mit Pesto','["dinner"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(10,'Couscous-Salat','["lunch"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(11,'Gemüse-Curry','["dinner"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(12,'Kartoffel-Lauch-Suppe','["dinner"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(13,'Ofengemüse','["dinner"]',2,'[]','','',0,0,NULL,'','auto','[]');
INSERT INTO "recipe" VALUES(14,'Migration Test','["lunch"]',2,'[{"name": "Mehl", "amount": 300, "unit": "g"}]','Testzubereitung','',1,0,NULL,'data:image/jpeg;base64,/9j/AAAA','only','[1]');
CREATE TABLE shopping_product (
                product_key TEXT PRIMARY KEY, category TEXT, stock INTEGER CHECK(stock IN (0,1)));
INSERT INTO "shopping_product" VALUES('mehl','Mehl, Reis & Nudeln',0);
CREATE TABLE shopping_week (
                week TEXT NOT NULL, product_key TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('buy','available','done')),
                PRIMARY KEY(week,product_key));
INSERT INTO "shopping_week" VALUES('2027-01-04','mehl','done');
CREATE INDEX meal_recipe ON meal(recipe_id,day);
CREATE INDEX meal_extra_recipe ON meal_extra(recipe_id,day);
CREATE INDEX day_recipe_recipe ON day_recipe(recipe_id,day);
COMMIT;