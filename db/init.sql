-- CanteenCard schema + seed. Loaded by postgres on first start
-- (docker-entrypoint-initdb.d). Runs only when the data volume is empty.

DROP TABLE IF EXISTS transactions, users CASCADE;

CREATE TABLE users (
    id       SERIAL PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role     TEXT NOT NULL,                 -- 'student' | 'cashier' | 'admin'
    balance  NUMERIC(8,2) NOT NULL DEFAULT 0
);

CREATE TABLE transactions (
    id         SERIAL PRIMARY KEY,
    kind       TEXT NOT NULL,               -- 'transfer' | 'topup'
    from_id    INTEGER REFERENCES users(id) ON DELETE CASCADE,
    to_id      INTEGER REFERENCES users(id) ON DELETE CASCADE,
    amount     NUMERIC(8,2) NOT NULL,
    message    TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT now()
);

-- admin (id 1), cashiers (ids 2..3)
INSERT INTO users (username,password,role,balance) VALUES ('admin','legacy-scrypt$scrypt:32768:8:1$kyIEZGLECTlDbb6v$3c7451640c716c5c3786df7ab7301bade9af2db60f8e9a0ac4c35b9a477f393eac923b4c22b355ec9ff6fee0911378ba1dd26b1572532265ecc970b383256ebf','admin',0);
INSERT INTO users (username,password,role,balance) VALUES ('cashier.wu','legacy-scrypt$scrypt:32768:8:1$zpqrs4flMNqzdz4l$b1f652f8fbbf1531c24a9aab20494937738ef66155c8fcb91e0ccfe09fa40e6fff66f0f373c8b4b05a545fc42c0d2dfc084cb011b161eb7b7e152456a6e005ab','cashier',0);
INSERT INTO users (username,password,role,balance) VALUES ('cashier.diaz','legacy-scrypt$scrypt:32768:8:1$nLm4pq4aVs1kcfz8$0e482b4cdec6136dbeba7bab99a0f443a5c2d4437ea92410b7fe29d545770bc5eec48c58ec735d3e05ad74f2d0bf74542e67018ae96c7c803319bfa41c53f490','cashier',0);

-- students (ids 4..15)
INSERT INTO users (username,password,role,balance) VALUES ('alice','scrypt:32768:8:1$MusELKTH7RlB0Tzt$ac4da333ac47d0dae50baef0d13798ab6a83cf76f8862563ddccafe263ff37cb0f2a1c4590b4bfe39f8d93cef7bfe2a7794f0eea25a6d40fcba94b6560e5be23','student',20.00);
INSERT INTO users (username,password,role,balance) VALUES ('bob','legacy-scrypt$scrypt:32768:8:1$dKfg97XwOOC7gGzZ$c80f5921265bb9e7fae1cd466343724616cc68edc6269992b685bbbccd7089cf495918c91c897ed123ebfbd0bde6c5415ffb71230e82b61a205146638323019c','student',12.50);
INSERT INTO users (username,password,role,balance) VALUES ('carol','legacy-scrypt$scrypt:32768:8:1$udECy9TK7Bq0EDIL$f1f148038aea10cfe16704d1b60730d78c5d614ab8820af669b0d0d40f27a3d7e2ad9ea2d205b3e1e49a799d86a369c90926099c5018990269428b88a778c980','student',31.00);
INSERT INTO users (username,password,role,balance) VALUES ('dave','legacy-scrypt$scrypt:32768:8:1$WPWMw53n2vnOVMtf$a0cd3a5a8197db7573e289287e56b27e4e45c146e135166e7e9a9e61253b0676885dac236fde41c74b39ba93ec926f195dc1eb076ff67b38c896ef24e4b83cc5','student',8.20);
INSERT INTO users (username,password,role,balance) VALUES ('eve','legacy-scrypt$scrypt:32768:8:1$d1PyXgmgt7k3hFGm$3059a487715379b5c7bbda1221e92a32b41fb299cf77cda77e98b586516970855b2c159c9c41764fea3116cf076061d32cf4e9f0ade06b560150a7746af9987d','student',45.00);
INSERT INTO users (username,password,role,balance) VALUES ('frank','legacy-scrypt$scrypt:32768:8:1$t8ZS6ck6R3GeCUWL$f169a828a1cec15d9e9ff261c39663319a862f82f1747c8fcae49266de624c6d4d988f23f45aec4ca8f6dc14cdea946f29fe8f7e590616dff5bfefbfaa20e0e8','student',3.80);
INSERT INTO users (username,password,role,balance) VALUES ('grace','legacy-scrypt$scrypt:32768:8:1$5eNe5BLbNpR9o7rq$4fee4a532f6cafda51cd4bc63b70a149369fc8bb6a6d479a2210aa69dda7fd536d6e89bb8fc58b723bf0bb5129446f217b3fd73e2332a34e62885d7c78a163f4','student',17.40);
INSERT INTO users (username,password,role,balance) VALUES ('heidi','legacy-scrypt$scrypt:32768:8:1$sVDT6t6EE4bLFwBw$1d71cc7da07a00992068518c26edf836c29fdea6d8f6ee9076b17d44b768c3431f9932da60ea72cd2a02357400e370a2a2d45b20e7c8451992f12ec6b4430c34','student',22.00);
INSERT INTO users (username,password,role,balance) VALUES ('ivan','legacy-scrypt$scrypt:32768:8:1$lDPfbDOf3IpmMQxY$6b9bc8659a6ceb33967dc4c3e1da97a6a3c025faf294035c067f28b706a3924e819817c51f96a57c2a13a7f6a1848e991245102f912ce6f7d3d544b8c3ec8305','student',9.90);
INSERT INTO users (username,password,role,balance) VALUES ('judy','legacy-scrypt$scrypt:32768:8:1$iP7OhEGjmgSCh889$3877bf918ba0d064bfe6c20121254bb27d34a6a233877f1aa075d237f42eaac483c03d48361f1975d4a0e184e2f4e1474fa2533ed79f264a27bfa30191ce50ca','student',60.00);
INSERT INTO users (username,password,role,balance) VALUES ('mallory','legacy-scrypt$scrypt:32768:8:1$axaL0UxSc6ttI6r7$db531d5ae5ff4a0c83efb2393c67de71912c6e6780985a8595a3b60fc2576fc9753d1163a1100faba7aa0cda2cbe22f92e935cf94e5d656d73f50e709e5a5354','student',14.30);
INSERT INTO users (username,password,role,balance) VALUES ('niaj','legacy-scrypt$scrypt:32768:8:1$s0Qvopt2XgB7CjpX$1063c289489c300e00a62655fac34eec7815ba1701c9b2ae9b40161228f2c6dc888e6d853a6135098285d239ef730fa2fae5af85c4f042888f2b26ec5085f5df','student',27.75);

-- transactions (ids 1..25)
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',5,6,4.50,'Thanks for lunch!',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '1 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('topup',2,7,20.00,'Top-up at the desk',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '2 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',4,5,3.00,'Coffee',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '3 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('topup',3,8,15.00,'Top-up at the desk',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '4 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',9,10,6.20,'Pizza share',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '5 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',11,12,2.50,'Bubble tea',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '6 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('topup',2,13,30.00,'Top-up at the desk',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '7 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',14,15,5.00,'Sorry I was late',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '8 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',6,4,7.50,'Noodles on Tuesday',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '9 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',7,8,1.80,'Vending machine',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '10 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('topup',3,5,10.00,'Top-up at the desk',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '11 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',10,11,9.00,'Birthday cake, my part',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '12 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',12,13,4.00,'Dumplings',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '13 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('topup',2,9,5.00,'Top-up at the desk',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '14 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',13,14,12.00,'Group dinner',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '15 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',15,6,3.30,'Sandwich',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '16 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('topup',3,10,25.00,'Top-up at the desk',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '17 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',8,9,2.00,'You forgot your card again',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '18 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',5,7,6.50,'Hot pot',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '19 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('topup',2,15,20.00,'Top-up at the desk',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '20 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',11,5,1.50,'Tea',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '21 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',6,10,8.00,'Salad and dessert',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '22 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('topup',3,12,10.00,'Top-up at the desk',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '23 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',14,13,4.20,'Thanks for yesterday',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '24 days');
INSERT INTO transactions (kind,from_id,to_id,amount,message,created_at) VALUES ('transfer',9,11,3.00,'Breakfast',TIMESTAMP '2026-11-02 12:00:00' + INTERVAL '25 days');
