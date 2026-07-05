-- Demo data: one customer + a small fleet. Load after schema.sql.
insert into customers (id, type, full_name, email, phone, city, postcode, marketing_consent, consent_at)
values ('11111111-1111-1111-1111-111111111111','b2c','Demo Customer','demo@example.com',
        '07700900000','Bristol','BS35 1AA', true, now());

insert into units (asset_tag, unit_type, model, btu, purchase_cost, status) values
 ('AC-001','portable_ac','Comfee 9000',9000,280,'available'),
 ('AC-002','portable_ac','Comfee 9000',9000,280,'available'),
 ('AC-003','portable_ac','Midea 12000',12000,340,'available'),
 ('DH-001','dehumidifier','Meaco 20L',null,180,'available');
