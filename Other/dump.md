# Dump database
mongodump `
  --uri="mongodb://localhost:27017" `
  --db=myDatabase `
  --out="D:\Backups\MongoDump"

# Zip the dump
Compress-Archive `
  -Path "D:\Backups\MongoDump\myDatabase" `
  -DestinationPath "D:\Backups\myDatabase_dump.zip" `
  -Force