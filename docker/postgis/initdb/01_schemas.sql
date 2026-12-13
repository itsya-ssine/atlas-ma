-- Runs once, on the first start of an empty PostGIS volume.
create extension if not exists postgis;

create schema if not exists raw;
create schema if not exists staging;
create schema if not exists intermediate;
create schema if not exists marts;
create schema if not exists quality;
