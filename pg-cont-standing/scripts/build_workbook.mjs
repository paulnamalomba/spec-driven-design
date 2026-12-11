import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const [assessmentPath, outputPath] = process.argv.slice(2);
if (!assessmentPath || !outputPath) throw new Error('Use: node build_workbook.mjs assessment.json output.xlsx');
const data = JSON.parse(await fs.readFile(assessmentPath, 'utf8'));
const book = Workbook.create();
const summary = book.worksheets.add('Summary');
summary.showGridLines = false;
const theme = { navy: '#164761', ink: '#203645', pale: '#E7F2F5' };
const fills = {
  'SAT': '#E0F2E7', 'UNSAT': '#F9CDD1', 'REVIEW': '#FFF2C3',
  'CHECK ENROLMENT': '#FFF2C3', 'NO NEW CODE': '#E8EEF1',
};
const descriptions = [
  ['SAT', 'Meets the standard readmission checks on the available evidence'],
  ['UNSAT', 'Unmet readmission requirement. Verify Senate permissions before posting.'],
  ['REVIEW', 'Decision-changing evidence still required'],
  ['NO NEW CODE', 'Existing CRS or programme disposition retained'],
  ['CHECK ENROLMENT', 'Current regular-term registration missing from the supplied CRS'],
];

function title(sheet, range, text) {
  const area = sheet.getRange(range);
  area.merge();
  const cell = range.split(':')[0];
  sheet.getRange(cell).values = [[text]];
  area.format.fill = theme.navy;
  area.format.font = { name: 'Calibri', size: 17, bold: true, color: '#FFFFFF' };
  area.format.rowHeight = 37;
  area.format.verticalAlignment = 'center';
}

summary.getRange('A1:D16').format.font = { name: 'Calibri', size: 11, color: theme.ink };
title(summary, 'A1:D1', `${data.year} CIV master’s readmission`);
summary.getRange('A2:D2').merge();
summary.getRange('A2').values = [[`Draft for convenor review  •  ${data.rows.length} CIV Data cases  •  ${data.matched} matched to the current CRS`]];
summary.getRange('A2:D2').format.fill = theme.pale;
summary.getRange('A2:D2').format.rowHeight = 25;
summary.getRange('A4:C4').values = [['Disposition','Cases','Basis']];
summary.getRange('A4:C4').format.fill = theme.navy;
summary.getRange('A4:C4').format.font = { name: 'Calibri', size: 11, bold: true, color: '#FFFFFF' };
summary.getRange('A5:C9').values = descriptions.map(([code,text]) => [code,data.counts[code]??0,text]);
for (const [i,[code]] of descriptions.entries()) {
  const row = i + 5;
  summary.getRange('A'+row+':B'+row).format.fill = fills[code];
  summary.getRange('A'+row+':D'+row).format.rowHeight = 23;
}
summary.getRange('B5:B9').format.horizontalAlignment = 'center';
for (const [i, note] of [
  `Scope: CIV Data in ${data.roster}. ${data.non_master_rows} out-of-scope roster rows excluded and ${data.duplicate_rows} duplicate rows consolidated.`,
  `Source: ${data.crs}. ${data.crs_outside_roster} current CIV master’s records outside the CIV Data roster were outside scope.`,
  'Rule basis: 2026 EBE Handbook 7b. Credit and research checks are listed with each case.',
  'Zero-credit dissertation preparation and journal-paper registrations are excluded from the taught-credit calculation.',
].entries()) {
  const row=i+11;
  summary.getRange('A'+row+':D'+row).merge();
  summary.getRange('A'+row).values = [[note]];
  summary.getRange('A'+row+':D'+row).format.rowHeight = 23;
}
for (const [i, n] of [173,68,580,130].entries()) {
  summary.getRange(String.fromCharCode(65+i)+'1').format.columnWidthPx = n;
}

const columns = [
  'Recommendation','Campus ID','Empl ID','Name','Full Plan','Supervisor','CRS Standing',
  'Registered Credits','Completed Credits','Annual Coursework','Research Evidence','CRS Page','Justification',
];
const widths = [152,104,92,220,112,223,98,111,112,192,291,67,590];
function listing(name, rows) {
  const sheet=book.worksheets.add(name);
  const bottom=Math.max(4,3+rows.length);
  sheet.showGridLines=false;
  const body=sheet.getRange('A1:M'+bottom);
  body.format.font={name:'Calibri',size:11,color:theme.ink};
  body.format.verticalAlignment='center';
  title(sheet,'A1:M1',name==='CIV Data'?'CIV Data roster and readmission recommendations':name);
  sheet.getRange('A2:M2').merge();
  sheet.getRange('A2').values=[[`${rows.length} cases  •  ${data.year} assessment  •  Credits refer to recognised taught registrations`]];
  sheet.getRange('A2:M2').format.rowHeight=21;
  const header=sheet.getRange('A3:M3');
  header.values=[columns];
  header.format.fill=theme.navy;
  header.format.font={name:'Calibri',size:11,bold:true,color:'#FFFFFF'};
  header.format.wrapText=true;
  header.format.rowHeight=33;
  if (rows.length) {
    sheet.getRange('A4:M'+bottom).values=rows;
    sheet.getRange('F4:M'+bottom).format.wrapText=true;
    sheet.getRange('G4:I'+bottom).format.horizontalAlignment='center';
    sheet.getRange('L4:L'+bottom).format.horizontalAlignment='center';
    sheet.getRange('H4:I'+bottom).format.numberFormat='0.##';
    for (const [index,row] of rows.entries()) {
      const excelRow=index+4;
      const lines=Math.max(Math.ceil(row[12].length/78),Math.ceil((row[10]??'').length/37));
      sheet.getRange('A'+excelRow).format.rowHeight=Math.max(26,lines*15+9);
      sheet.getRange('A'+excelRow).format.fill=fills[row[0]];
    }
  }
  for (const [i,n] of widths.entries()) {
    sheet.getRange(String.fromCharCode(65+i)+'1').format.columnWidthPx=n;
  }
  sheet.freezePanes.freezeRows(3);
}

listing('CIV Data',data.rows);
for (const disposition of ['SAT','UNSAT','REVIEW']) {
  listing(disposition,data.rows.filter(row=>row[0]===disposition));
}
listing('Roster Checks',data.rows.filter(row=>['NO NEW CODE','CHECK ENROLMENT'].includes(row[0])));

const file=await SpreadsheetFile.exportXlsx(book);
await file.save(outputPath);
