import { ApiError, need } from './errors.mjs';

// Matches READ-ONLY-GRANTS.sql.example. Table-wide SELECT would also expose
// future/private columns, so even a SELECT-only broader grant is rejected.
export const GAME_COLUMN_ALLOWLIST=Object.freeze(Object.fromEntries(Object.entries({
  accounts:'id name level exp money bank rub donate_current donate_total premium premium_date dx_vip_floor car_slots vip_slots x2_exp_until rp_admin_rank rp_admin_bits rp_core rp_grade admin_warn dx_admin_style dx_admin_color dx_admin_tag rp_duty_sec',
  bank_accounts:'id uid name balance reg_time',
  ownable_cars:'id owner_id model_id number platetype status mileage health fuel_litres create_time expire_time',
  houses:'id owner_id name type price rent_price rp_buy rp_buy_p rp_rent rp_rent_p improvements rp_entry rp_slot lock rent_time eviction dxp_receipt',
  business:'id owner_id name type price rent_price lock rent_time eviction dxp_receipt',
  fuel_stations:'id owner_id name price rent_price lock rent_time eviction',
  houses_renters:'id owner_id house_id room_id rent_time time',
  hotels:'id owner_id hotel_id rent_time status',
  entrances:'id floors',
  blackpass:'account_id season level exp premium claimed_std claimed_prem marathon_day marathon_claimed marathon_time tasks_time',
  blackpass_tasks:'id account_id season task_id weekly progress done claimed issued_at slot',
  mirage_owner_binding:'slot account_id',
}).map(([table,columns])=>[table,Object.freeze(columns.split(' '))])));

// Metadata only, never SHOW GRANTS (which can include authentication material).
// MariaDB PUBLIC grants apply to everyone even when CURRENT_ROLE() is NULL.
const principalFilter="GRANTEE IN (?, 'PUBLIC', '''PUBLIC''', '''PUBLIC''@''''')";
export const ROLE_AUDIT_SQL=Object.freeze({
  identity:'SELECT CURRENT_USER() AS authenticated_user,CURRENT_ROLE() AS active_role,DATABASE() AS selected_database',
  global:`SELECT GRANTEE,PRIVILEGE_TYPE,IS_GRANTABLE FROM information_schema.USER_PRIVILEGES WHERE ${principalFilter}`,
  schema:`SELECT GRANTEE,TABLE_SCHEMA,PRIVILEGE_TYPE,IS_GRANTABLE FROM information_schema.SCHEMA_PRIVILEGES WHERE ${principalFilter}`,
  table:`SELECT GRANTEE,TABLE_SCHEMA,TABLE_NAME,PRIVILEGE_TYPE,IS_GRANTABLE FROM information_schema.TABLE_PRIVILEGES WHERE ${principalFilter}`,
  column:`SELECT GRANTEE,TABLE_SCHEMA,TABLE_NAME,COLUMN_NAME,PRIVILEGE_TYPE,IS_GRANTABLE FROM information_schema.COLUMN_PRIVILEGES WHERE ${principalFilter}`,
  roles:'SELECT ROLE_NAME FROM information_schema.APPLICABLE_ROLES WHERE GRANTEE IN (?,?)',
});
// Metadata views may hide inherited PUBLIC privileges from this limited user.
// This query must be DENIED: LIMIT 0 never reads password values/player rows.
export const PRIVATE_COLUMN_DENIAL_SQL='SELECT `password` FROM `accounts` LIMIT 0';

const rejected=()=>new ApiError('GAME_DB_ROLE_REJECTED',503);

/** Fail closed before service readiness; no gameplay rows or auth hashes read. */
export async function verifyGameDatabaseRole(pool,database) {
  let connection;
  try {
    need(pool && typeof pool.getConnection==='function' && typeof database==='string' && database.length>0,'GAME_DB_ROLE_REJECTED',503);
    connection=await pool.getConnection();
    const query=async(key,params=[])=>{
      const [rows]=await connection.execute(ROLE_AUDIT_SQL[key],params);
      need(Array.isArray(rows),'GAME_DB_ROLE_REJECTED',503);return rows;
    };
    const identity=await query('identity');
    need(identity.length===1,'GAME_DB_ROLE_REJECTED',503);
    const {authenticated_user:principal,active_role:role,selected_database:selected}=identity[0];
    // Also blocks accidentally merging the previous game/root .env. The host
    // remains server-authenticated metadata, not a hardcoded deployment IP.
    need(typeof principal==='string' && /^rrp_miniapp_ro@[^@\r\n']+$/.test(principal) && selected===database && (role===null || role==='NONE'),'GAME_DB_ROLE_REJECTED',503);
    const grantee="'rrp_miniapp_ro'@'"+principal.slice('rrp_miniapp_ro@'.length)+"'";
    const globals=await query('global',[grantee]);
    need(globals.every(row=>row.PRIVILEGE_TYPE==='USAGE' && row.IS_GRANTABLE==='NO'),'GAME_DB_ROLE_REJECTED',503);
    need((await query('schema',[grantee])).length===0,'GAME_DB_ROLE_REJECTED',503);
    need((await query('table',[grantee])).length===0,'GAME_DB_ROLE_REJECTED',503);
    need((await query('roles',[principal,grantee])).length===0,'GAME_DB_ROLE_REJECTED',503);
    const columns=await query('column',[grantee]);
    const expected=new Set(Object.entries(GAME_COLUMN_ALLOWLIST).flatMap(([table,names])=>names.map(name=>table+'.'+name)));
    const seen=new Set();
    for(const row of columns) {
      const key=row.TABLE_NAME+'.'+row.COLUMN_NAME;
      need(row.TABLE_SCHEMA===database && row.PRIVILEGE_TYPE==='SELECT' && row.IS_GRANTABLE==='NO' && expected.has(key) && !seen.has(key),'GAME_DB_ROLE_REJECTED',503);
      seen.add(key);
    }
    need(seen.size===expected.size,'GAME_DB_ROLE_REJECTED',503);
    let privateColumnDenied=false;
    try {await connection.execute(PRIVATE_COLUMN_DENIAL_SQL);}
    catch(error) {
      need(error?.errno===1142 || error?.errno===1143,'GAME_DB_ROLE_REJECTED',503);
      privateColumnDenied=true;
    }
    need(privateColumnDenied,'GAME_DB_ROLE_REJECTED',503);
    return true;
  } catch {throw rejected();}
  finally {connection?.release();}
}
