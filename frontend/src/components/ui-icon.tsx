export type IconName = "compass"|"disc"|"users"|"library"|"grid"| "check-circle"|"heart"|"bookmark"|"headphones"|"pen"|"plus"|"trash"|"list-plus"|"arrow-up"|"arrow-down"|"arrow-left"|"arrow-right"|"arrow-up-right"|"refresh-ccw"|"chevron-right"|"search";
const paths:Record<IconName,string> = {
"compass":"M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M16 8l-2.5 5.5L8 16l2.5-5.5L16 8Z",
"disc":"M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0M12 5a7 7 0 0 1 7 7",
"users":"M16 21v-2a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v2M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0M22 21v-2a4 4 0 0 0-3-3.87M17 3a4 4 0 0 1 0 8",
"library":"M4 4h4v16H4ZM10 4h4v16h-4ZM16 5l3-1 4 15-3 1Z",
"grid":"M3 3h7v7H3ZM14 3h7v7h-7ZM3 14h7v7H3ZM14 14h7v7h-7Z",
"check-circle":"M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M7.5 12l3 3 6-6",
heart:"M20.8 4.6a5.5 5.5 0 0 0-7.8 0l-1 1-1-1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8Z",
bookmark:"M6 3h12v18l-6-4-6 4Z",headphones:"M3 14v-3a9 9 0 0 1 18 0v3M3 13h4v7H5a2 2 0 0 1-2-2Zm18 0h-4v7h2a2 2 0 0 0 2-2Z",
pen:"m14 5 5 5M4 20l5-1 12-12-5-5L4 14Z",plus:"M12 5v14M5 12h14",trash:"M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14M10 10v7m4-7v7","list-plus":"M4 6h12M4 12h12M4 18h8M18 15v6m-3-3h6",
"arrow-up":"m6 10 6-6 6 6M12 4v16","arrow-down":"m6 14 6 6 6-6M12 4v16","arrow-left":"M20 12H4m6-6-6 6 6 6","arrow-right":"M4 12h16m-6-6 6 6-6 6","refresh-ccw":"M3 11a9 9 0 1 1 2.4 7M3 4v7h7","arrow-up-right":"M6 18 18 6M7 6h11v11","chevron-right":"m9 6 6 6-6 6",search:"M16 10a6 6 0 1 1-12 0 6 6 0 0 1 12 0m-2 5 6 6"};
export function UiIcon({name,size=20,inline=false}:{name:IconName;size?:number;inline?:boolean}) { return <svg aria-hidden="true" width={inline?"1em":size} height={inline?"1em":size} style={inline?{display:"inline-block",verticalAlign:"-0.125em",flexShrink:0}:undefined} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]}/></svg>; }

