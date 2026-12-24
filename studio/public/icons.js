const paths={
 share:'M12 15V3m-5 5 5-5 5 5M4 13v7h16v-7',
 folder:'M2 19V5q0-1 1-1h6l3 3h8q1 0 1 1v2M2 19l3-9h18l-3 10H3Z',
 save:'M4 3h13l4 4v13q0 1-1 1H4q-1 0-1-1V4Z M8 3v6h8V3M7 21v-8h10v8',
 cube:'M12 2 3 7v10l9 5 9-5V7L12 2 M3 7l9 5 9-5M12 12v10',
 down:'m6 9 6 6 6-6',undo:'m9 5-6 6 6 6M3 11h11q6 0 7 8',redo:'m15 5 6 6-6 6m6-6H10q-6 0-7 8',
 expand:'M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5',minus:'M5 12h14',plus:'M5 12h14M12 5v14',
 focus:'M9 3H4v5m11-5h5v5M4 16v5h5m6 0h5v-5 M8 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0',
 orbit:'M7 6C-1 8 0 16 11 17m5 0c9-2 8-10 0-11M8 14l4 3-4 3M10 9a2 2 0 1 0 4 0 2 2 0 1 0-4 0',
 reset:'M3 4v6h6M3 10a9 9 0 1 1 2 8',
 camera:'M2 8q0-1 2-1h3l2-3h6l2 3h3q2 0 2 2v10q0 1-2 1H4q-2 0-2-2ZM8 13a4 4 0 1 0 8 0 4 4 0 1 0-8 0',
 next:'M4 12h16m-7-7 7 7-7 7',back:'M20 12H4m7-7-7 7 7 7',check:'m5 12 4 4 10-10',
 facade:'M2 4h20v16H2ZM2 9h20M2 15h20M8 4v5m9-5v5M12 9v6M7 15v5m10-5v5',
 roof:'M2 14 9 4h6l7 10M9 4l7 10h6M5 13v7h14v-6m-7-6 6 0',
 openings:'M3 21V3h18v18M1 21h22M4 11h16M12 4v17',
 size:'M3 15 15 3l6 6L9 21ZM7 11l3 3m0-6 2 2m1-5 3 3',
 swatch:'M4 20h16M12 4l4 4L6 18H2v-4ZM13 3l1-1 4 4-1 1',
 close:'m5 5 14 14m0-14L5 19',play:'M7 4v16l13-8Z',pause:'M8 5v14M16 5v14',download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5'
}
export function icon(name){
 return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[name]+'"/></svg>'
}
document.querySelectorAll('i[data-icon]').forEach(i=>i.outerHTML=icon(i.dataset.icon))
