BEGIN TRANSACTION;
CREATE TABLE IF NOT EXISTS "userDetails" (
	"id"	INTEGER NOT NULL,
	"userName"	TEXT NOT NULL,
	"emailId"	TEXT NOT NULL UNIQUE,
	"oAuth"	TEXT UNIQUE,
	"password"	TEXT NOT NULL,
	"espID"	TEXT DEFAULT 'XX:XX:XX:XX:XX:XX',
	FOREIGN KEY("espID") REFERENCES "espDetails"("macADD"),
	PRIMARY KEY("id" AUTOINCREMENT)
);
CREATE TABLE IF NOT EXISTS "irrigation_rules" (
	"id"	INTEGER NOT NULL,
	"espID"	TEXT NOT NULL DEFAULT 'XX:XX:XX:XX:XX:XX',
	"ActiveStart"	DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
	"ActiveEnd"	DATETIME,
	"Rule"	TEXT NOT NULL,
	FOREIGN KEY("espID") REFERENCES "espDetails"("macADD"),
	PRIMARY KEY("id" AUTOINCREMENT)
);
CREATE TABLE IF NOT EXISTS "espDetails" (
	"macADD"	TEXT NOT NULL DEFAULT 'XX:XX:XX:XX:XX:XX' UNIQUE,
	"userID"	INTEGER NOT NULL UNIQUE,
	"lastActive"	DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
	FOREIGN KEY("userID") REFERENCES "userDetails"("id"),
	PRIMARY KEY("macADD")
);
CREATE TABLE IF NOT EXISTS "farmDetails" (
	"id"	INTEGER,
	"userID"	INTEGER NOT NULL UNIQUE,
	"espID"	TEXT NOT NULL DEFAULT 'XX:XX:XX:XX:XX:XX' UNIQUE,
	"location"	TEXT NOT NULL,
	"totalArea"	INTEGER NOT NULL,
	"soilType"	TEXT NOT NULL,
	"cropType"	TEXT NOT NULL,
	PRIMARY KEY("id" AUTOINCREMENT),
	FOREIGN KEY("espID") REFERENCES "espDetails"("macADD"),
	FOREIGN KEY("userID") REFERENCES "userDetails"("id")
);
CREATE TABLE IF NOT EXISTS "esp_logs" (
	"entry_id"	INTEGER,
	"espID"	TEXT NOT NULL DEFAULT 'XX:XX:XX:XX:XX:XX',
	"temperature"	FLOAT NOT NULL,
	"humidity"	FLOAT NOT NULL,
	"relay"	INTEGER NOT NULL DEFAULT 0,
	"entry_timestamp"	DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
	PRIMARY KEY("entry_id" AUTOINCREMENT),
	FOREIGN KEY("espID") REFERENCES "espDetails"("macADD")
);
CREATE TABLE IF NOT EXISTS "notifications" (
	"id"	INTEGER NOT NULL,
	"userID"	INTEGER NOT NULL,
	"title"	TEXT NOT NULL,
	"description"	TEXT,
	"category"	TEXT NOT NULL DEFAULT 'info',
	"dateTime"	DATETIME DEFAULT CURRENT_TIMESTAMP,
	PRIMARY KEY("id" AUTOINCREMENT),
	FOREIGN KEY("userID") REFERENCES "userDetails"("id")
);
CREATE TABLE IF NOT EXISTS "chats" (
	"id"	TEXT UNIQUE,
	"userID"	INTEGER,
	"chatData"	TEXT,
	PRIMARY KEY("id"),
	FOREIGN KEY("userID") REFERENCES "userDetails"("id")
);
INSERT INTO "userDetails" ("id","userName","emailId","oAuth","password","espID") VALUES (1,'TestUser','test@test.test','','12345678','XX:XX:XX:XX:XX:XX');
INSERT INTO "espDetails" ("macADD","userID","lastActive") VALUES ('XX:XX:XX:XX:XX:XX',1,'2025-12-19 23:00:00');
INSERT INTO "esp_logs" ("entry_id","espID","temperature","humidity","relay","entry_timestamp") VALUES (1,'XX:XX:XX:XX:XX:XX',11.0,38.0,0,'2025-12-19 00:00:00'),
 (2,'XX:XX:XX:XX:XX:XX',11.0,36.0,0,'2025-12-19 01:00:00'),
 (3,'XX:XX:XX:XX:XX:XX',11.0,34.0,0,'2025-12-19 02:00:00'),
 (4,'XX:XX:XX:XX:XX:XX',12.0,30.0,0,'2025-12-19 03:00:00'),
 (5,'XX:XX:XX:XX:XX:XX',13.0,26.0,0,'2025-12-19 04:00:00'),
 (6,'XX:XX:XX:XX:XX:XX',15.0,22.0,0,'2025-12-19 05:00:00'),
 (7,'XX:XX:XX:XX:XX:XX',18.0,20.0,0,'2025-12-19 06:00:00'),
 (8,'XX:XX:XX:XX:XX:XX',21.0,19.0,0,'2025-12-19 07:00:00'),
 (9,'XX:XX:XX:XX:XX:XX',24.0,19.0,0,'2025-12-19 08:00:00'),
 (10,'XX:XX:XX:XX:XX:XX',26.0,19.0,0,'2025-12-19 09:00:00'),
 (11,'XX:XX:XX:XX:XX:XX',28.0,19.0,0,'2025-12-19 10:00:00'),
 (12,'XX:XX:XX:XX:XX:XX',29.0,19.0,0,'2025-12-19 11:00:00'),
 (13,'XX:XX:XX:XX:XX:XX',29.0,19.0,0,'2025-12-19 12:00:00'),
 (14,'XX:XX:XX:XX:XX:XX',29.0,20.0,0,'2025-12-19 13:00:00'),
 (15,'XX:XX:XX:XX:XX:XX',28.0,22.0,0,'2025-12-19 14:00:00'),
 (16,'XX:XX:XX:XX:XX:XX',27.0,25.0,0,'2025-12-19 15:00:00'),
 (17,'XX:XX:XX:XX:XX:XX',25.0,29.0,0,'2025-12-19 16:00:00'),
 (18,'XX:XX:XX:XX:XX:XX',23.0,33.0,0,'2025-12-19 17:00:00'),
 (19,'XX:XX:XX:XX:XX:XX',21.0,38.0,0,'2025-12-19 18:00:00'),
 (20,'XX:XX:XX:XX:XX:XX',19.0,43.0,0,'2025-12-19 19:00:00'),
 (21,'XX:XX:XX:XX:XX:XX',18.0,48.0,0,'2025-12-19 20:00:00'),
 (22,'XX:XX:XX:XX:XX:XX',17.0,52.0,0,'2025-12-19 21:00:00'),
 (23,'XX:XX:XX:XX:XX:XX',16.0,55.0,0,'2025-12-19 22:00:00'),
 (24,'XX:XX:XX:XX:XX:XX',15.0,58.0,0,'2025-12-19 23:00:00');
INSERT INTO "notifications" ("id","userID","title","description","category","dateTime") VALUES (1,1,'Low Soil Moisture','The soil moisture level is below the threshold in Field A.','warn','2026-01-16 10:41:00'),
 (2,1,'New Weather Alert','A new weather alert has been issued for your area.','info','2026-01-16 10:36:00'),
 (3,1,'Irrigation Completed','The irrigation cycle for Field B has been successfully completed.','success','2026-01-16 10:31:00'),
 (4,1,'Pest Detected','Pests have been detected in Field C. Please take necessary actions.','danger','2026-01-16 10:26:00'),
 (5,1,'Nutrient Deficiency','Nutrient deficiency detected in Crop D. Consider fertilization.','warn','2026-01-16 10:21:00');
COMMIT;
