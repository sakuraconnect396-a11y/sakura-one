import assert from 'node:assert/strict';
import {chromium,webkit,devices} from '../../tests/reflection-052/node_modules/playwright/index.mjs';
import {startReviewDemo} from './demo-server.mjs';

const targets=[['Android',chromium,'Pixel 7'],['iPhone',webkit,'iPhone 13']];
for(const [label,engine,device] of targets){
  if(process.env.GARMIN_BROWSER&&process.env.GARMIN_BROWSER!==label)continue;
  const browser=await engine.launch();
  const demo=await startReviewDemo({loseFirstReply:true});
  try{
    const page=await browser.newPage(devices[device]);
    await page.goto(demo.url);
    await page.getByText('3.125 km ／ 15分',{exact:true}).waitFor();
    assert.equal(await page.getByRole('listitem').count(),1);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
    assert.equal(demo.savedCount(),0);
    await page.getByRole('button',{name:'日誌に保存',exact:true}).click();
    await page.getByText('保存を確認できません。「保存を再試行」を押してください。',{exact:true}).waitFor();
    assert.equal(await page.getByRole('listitem').count(),1);
    await page.getByRole('button',{name:'保存を再試行',exact:true}).click();
    await page.getByText('日誌に保存済みです。',{exact:true}).waitFor();
    assert.equal(await page.getByRole('listitem').count(),0);
    assert.equal(demo.savedCount(),1);
    await page.reload();
    await page.getByText('新しい記録候補はありません。',{exact:true}).waitFor();

    const revoked=await startReviewDemo();
    try{
      await page.goto(revoked.url);
      const stale=page.getByRole('button',{name:'日誌に保存',exact:true});
      await stale.waitFor();
      revoked.disconnect();
      await stale.click();
      await page.getByText('ガーミンとの連携が解除されています。',{exact:true}).waitFor();
      assert.equal(await page.getByRole('listitem').count(),0);
      assert.equal(revoked.savedCount(),0);
    }finally{await revoked.close();}
    const similar=await startReviewDemo({withSimilar:true});
    try{
      await page.goto(similar.url);
      await page.getByRole('button',{name:'日誌に保存',exact:true}).click();
      await page.getByText('似た日誌が見つかりました。まだ保存していません。',{exact:true}).waitFor();
      assert.equal(similar.savedCount(),0);
      await page.getByRole('button',{name:'別の練習として保存',exact:true}).click();
      await page.getByText('日誌に保存しました。',{exact:true}).waitFor();
      assert.equal(similar.savedCount(),1);
    }finally{await similar.close();}
    const duplicate=await startReviewDemo({withSimilar:true});
    try{
      await page.goto(duplicate.url);
      await page.getByRole('button',{name:'日誌に保存',exact:true}).click();
      await page.getByRole('button',{name:'同じ練習なので候補から外す',exact:true}).click();
      await page.getByText('候補から外しました。既存の日誌は変更していません。',{exact:true}).waitFor();
      assert.equal(duplicate.savedCount(),0);
      assert.equal(duplicate.redeliver(),false);
      await page.reload();
      await page.getByText('新しい記録候補はありません。',{exact:true}).waitFor();
    }finally{await duplicate.close();}
    console.log('PASS',label,'candidate review, explicit save, lost reply, retry and revoked consent');
  }finally{
    await browser.close();
    await demo.close();
  }
}
