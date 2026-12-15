// Private album read adapter. Not wired into the production UI.
export function createAlbumReader(client) {
  if (!client || typeof client.from !== 'function' || !client.storage) throw new TypeError('Authenticated client required');
  const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  function checkId(id) { if (typeof id !== 'string' || !uuid.test(id)) throw new TypeError('Invalid ID'); }
  return {
    async list(team, album) {
      checkId(team); checkId(album);
      const {data,error} = await client.from('album_media')
        .select('id,team_id,album_id,media_type,file_name,file_size,created_at')
        .eq('team_id',team).eq('album_id',album).eq('upload_state','ready')
        .order('created_at',{ascending:false}).limit(100);
      if(error) throw error;
      return data ?? [];
    },
    async download(team, album, id) {
      checkId(team); checkId(album); checkId(id);
      const {data,error} = await client.from('album_media')
        .select('storage_path,file_size').eq('team_id',team).eq('album_id',album)
        .eq('id',id).eq('upload_state','ready').single();
      if(error) throw error;
      const path = team+'/'+album+'/'+id;
      if(data?.storage_path !== path || !Number.isSafeInteger(data.file_size) || data.file_size<1 || data.file_size>20971520) throw new Error('Invalid media metadata');
      const result = await client.storage.from('sakura-albums').download(path);
      if(result.error) throw result.error;
      if(!result.data || result.data.size !== data.file_size) throw new Error('Media size mismatch');
      return result.data;
    }
  };
}
