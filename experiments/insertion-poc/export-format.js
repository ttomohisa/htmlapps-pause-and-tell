import {buildTimeline} from './timeline.js';
const formats=Object.freeze({
  webm:Object.freeze({extension:'webm',mime:'video/webm',video:'vp8',audio:'opus',maxSeconds:600}),
  mp4:Object.freeze({extension:'mp4',mime:'video/mp4',video:'avc',audio:'aac',maxSeconds:30})
});
export function exportFormat(value){if(!formats[value])throw Error('Unknown export format');return formats[value];}

// The track already accounts for rotation. Bound the size of each retained
// freeze frame and use the same even pixel grid for drawing and both encoders.
export function outputDimensions(width,height) {
  if (![width,height].every(value=>Number.isFinite(value) && value>=2)) {
    throw new RangeError('Invalid video dimensions');
  }
  const longEdge=Math.max(width,height),shortEdge=Math.min(width,height);
  const even=value=>{
    // Multiply before dividing to avoid rounding an exact 1440 down to 1438.
    const scaled=Math.min(value,value*1920/longEdge,value*1080/shortEdge);
    return Math.max(2,2*Math.floor(scaled/2));
  };
  return {width:even(width),height:even(height)};
}

export function resultFilename(value,mime){
  const extension=mime==='video/mp4'?'mp4':'webm';
  const name=value.replace(/[<>:"/\\|?*\u0000-\u001f\u007f]/g,'-').replace(/[. ]+$/g,'').replace(/\.(webm|mp4)$/i,'').trim();
  return (name||'video-explained')+'.'+extension;
}

// Advisory edit budget; the exporter independently enforces the same ceiling.
export function compositionBudget(sourceSeconds,notes,value,fps) {
  const limit=exportFormat(value).maxSeconds;
  const duration=buildTimeline(sourceSeconds,notes,fps).duration;
  return {duration,limit,remaining:Math.max(0,limit-duration),exceeded:duration>limit};
}
