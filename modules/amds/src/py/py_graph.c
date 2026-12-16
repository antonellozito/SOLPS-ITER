/* The graphs of the Python interface: the graph view of the graph
   dialog and its PostScript printing (amgraph.c). The drawing and
   PostScript code is amgraph.c itself, included below, so that the
   coordinates and the PostScript numbers are those of the Motif program
   (same compiler, same flags, same contractions); the screen view
   records its calls for Python (PyGraphProc), which draws them, and asks
   Python for the text extents. The calculation process, the timers and
   the fields of the dialog are on the Python side. */

#include <stdio.h>
#include "py_amds.h"

typedef unsigned long Font;             /* the X font id of the view */

/* The drawing and PostScript code is amgraph.c itself, without its Motif
   parts; the screen view of the Python interface is defined below */
#define AMDS_PY
struct _GView;
static void* GDV_Free(struct _GView* w);
static void GDV_SetMode(struct _GView* w,int mode);
static void GDV_DrawLine(struct _GView* w,double x1,double y1,
    double x2,double y2);
static void GDV_DrawText(struct _GView* w,double x,double y,
    char* text,int flags);
static void GDV_GetTextExtent(struct _GView* w,char* text,double* px,
    double* py);
static void GDV_Clear(struct _GView* gv,int bExpose);
#include "amgraph.c"

/* Calls of the screen view and events for Python: op 'M' mode (i), 'L'
   line (a,b,c,d), 'T' text (a,b position, i flags, text), 'E' text extent
   (a,b), 'C' clear (i: with exposure), 'U' repaint timer (i: 1 start,
   0 cancel) */
typedef void (*PyGraphProc)(int id,int op,int i,double a,double b,double c,
    double d,char* text);
typedef void (*PyGraphTextProc)(int id,char* text,double* px,double* py);

static PyGraphProc pyGraph=NULL;
static PyGraphTextProc pyGraphText=NULL;

void SetPyGraphProcs(PyGraphProc graph,PyGraphTextProc text) {
  pyGraph=graph;
  pyGraphText=text;
}

static void Rec(GraphDlg dlg,int op,int i,double a,double b,double c,
    double d,char* text) {
  if (pyGraph!=NULL) pyGraph(dlg->id,op,i,a,b,c,d,text);
}

/* Repaint timer (the timer is on the Python side) */

static void AddGraphDlgUpdate(GraphDlg dlg) {
  Rec(dlg,'U',1,0,0,0,0,NULL);
}

static void CancelGraphDlgUpdate(GraphDlg dlg) {
  Rec(dlg,'U',0,0,0,0,0,NULL);
}

/* The screen view: its calls as records for Python */

static void* GDV_Free(struct _GView* w) {
  Free(w);

  return NULL;
}

static void GDV_SetMode(struct _GView* w,int mode) {
  Rec((GraphDlg)w->x,'M',mode,0,0,0,0,NULL);
}

static void GDV_DrawLine(struct _GView* w,double x1,double y1,
    double x2,double y2) {
  Rec((GraphDlg)w->x,'L',0,x1,y1,x2,y2,NULL);
}

static void GDV_DrawText(struct _GView* w,double x,double y,
    char* text,int flags) {
  Rec((GraphDlg)w->x,'T',flags,x,y,0,0,text);
}

/* The extent of a text in the label font of the dialog; 1 x 1 without a
   window, as GDV_GetTextExtent */
static void GDV_GetTextExtent(GView w,char* text,double* px,double* py) {
  GraphDlg dlg=(GraphDlg)w->x;
  double dx=1,dy=1;

  if (dlg->realized && pyGraphText!=NULL) pyGraphText(dlg->id,text,&dx,&dy);
  Rec(dlg,'E',0,dx,dy,0,0,text);

  if (px!=NULL) *px=dx;
  if (py!=NULL) *py=dy;
}

static void GDV_Clear(struct _GView* gv,int bExpose) {
  Rec((GraphDlg)gv->x,'C',bExpose,0,0,0,0,NULL);
}

/* The dialog: the core part of the callbacks of amgraph.c *************/

/* CreateGraphDlg, the graph part */
GraphDlg PyCreateGraph(View w,int id) {
  GraphDlg dlg;

  dlg=Malloc(sizeof(*dlg));
  memset(dlg,0,sizeof(*dlg));
  dlg->w=w;
  dlg->id=id;
  dlg->lines=CreateGroup();
  dlg->gv=CreateGraphDlgGView(dlg);
  dlg->calcReaction=NULL;
  return dlg;
}

/* The drawing area got its window */
void PyGraphRealize(GraphDlg dlg) {
  dlg->realized=1;
}

/* CbGraphDlgResize (resize, and the dialog mapped) */
void PyGraphResize(GraphDlg dlg,int width,int height) {
  dlg->gv->width=width;
  dlg->gv->height=height;

  if (!dlg->realized) return;

  dlg->gv->Clear(dlg->gv,True);
}

/* CbGraphDlgExpose */
void PyGraphExpose(GraphDlg dlg) {
  CancelGraphDlgUpdate(dlg);
  RepaintGraph(dlg->gv);
}

/* ToRepaintGraphDlg when no calculation runs */
void PyGraphRepaint(GraphDlg dlg) {
  RepaintGraph(dlg->gv);
}

/* UpdateGraphDlg, a calculation just ended: the curves of its reaction
   from the output of the program (file name) */
void PyGraphCalcDone(GraphDlg dlg,char* fileName) {
  GraphLine gl;
  Group g;
  Index ix;
  int i;
  FILE* f;

  f=fopen(fileName,"r");
  if (f==NULL) return;

  for (gl=Group1st(dlg->lines,&ix);gl!=NULL;gl=Next(&ix))
    if (gl->r==dlg->calcReaction) DelGraphLine(gl);

  g=CreateGroup();
  for (i=0;i<GD_DENSITIES;i++) if (dlg->vDensity[i]!=V_NONE) GroupAdd(g,
    AddGraphLine(dlg,dlg->calcReaction,
    dlg->vT1,dlg->vT2,dlg->vDensity[i],i));

  ReadGraphDlgLines(g,f);
  FreeGroup(g);

  fclose(f);
  dlg->calcReaction=NULL;
}

/* UpdateGraphDlg after the fields are read (Python: strtod as
   GetXmTextDouble) and the selection is known: the area, the curves not
   wanted any more, then the first reaction to calculate (NULL: none) */
Reaction PyGraphUpdate(GraphDlg dlg,double vT1,double vT2,double vY1,
    double vY2,double* vDensity,Group g) {
  GraphLine gl;
  Reaction r;
  Index ix,ixr;
  int i;

  dlg->vT1=vT1;
  dlg->vT2=vT2;
  dlg->vY1=vY1;
  dlg->vY2=vY2;

  for (i=0;i<GD_DENSITIES;i++)
    dlg->vDensity[i]=vDensity[i];

  /* Change area displayed if needed */

  if (dlg->vT1!=V_NONE && dlg->vT1>0 && dlg->vT2!=V_NONE && dlg->vT2>0 &&
      dlg->vY1!=V_NONE && dlg->vY1>0 && dlg->vY2!=V_NONE && dlg->vY2>0)
    SetGraphArea(dlg,log10(dlg->vT1),log10(dlg->vY1),
        log10(dlg->vT2),log10(dlg->vY2));

  /* Remove unneeded GraphLines */

  for (gl=Group1st(dlg->lines,&ix);gl!=NULL;gl=Next(&ix)) {
    if (!InGroup(g,gl->r) || gl->t1!=dlg->vT1 || gl->t2!=dlg->vT2 ||
        gl->d!=dlg->vDensity[gl->dNumber]) DelGraphLine(gl);
  }

  if (dlg->vT1==V_NONE || dlg->vT2==V_NONE) return NULL;

  /* Look for needed but not present GraphLines */

  for (r=Group1st(g,&ixr);r!=NULL;r=Next(&ixr)) {
    for (i=0;i<GD_DENSITIES;i++) if (dlg->vDensity[i]!=V_NONE) {
      for (gl=Group1st(dlg->lines,&ix);gl!=NULL;gl=Next(&ix)) {
        if (dlg->vT1==gl->t1 && dlg->vT2==gl->t2 &&
            dlg->vDensity[i]==gl->d && r==gl->r) goto Found;
      }
      goto CalculateIt;
      Found:;
    }
  }

  return NULL; /* Everything needed is present */

  CalculateIt:

  dlg->calcReaction=r;
  return r;
}

/* CbFit: the vertical range of the curves as the texts of Y1 and Y2 */
void PyGraphFit(GraphDlg dlg,char* s1,char* s2) {
  GraphLine gl;
  Index ix;
  int i;
  double y1=MAXDOUBLE,y2=-MAXDOUBLE;

  for (gl=Group1st(dlg->lines,&ix);gl!=NULL;gl=Next(&ix)) {
    for (i=0;i<gl->numPoints;i++) {
      y1=min(y1,gl->xy[i].y);
      y2=max(y2,gl->xy[i].y);
    }
  }

  if (y1>y2) {y1=-20;y2=-10;}
  if (y1==y2) {y1-=1;y2+=1;}

  y1=pow(10,y1);
  y2=pow(10,y2);

  sprintf(s1,"%1.2e",y1);
  sprintf(s2,"%1.2e",y2);
}

/* CbPrintOk: the PostScript view (NULL: invalid size), its output to a
   file or to an open descriptor (closed), its end */
GView PyGraphPsCreate(GraphDlg dlg,double width,double height,
    double margin,int bBW) {
  return CreatePsGView(dlg->gv,width*72,height*72,margin*72,bBW);
}

int PyGraphPsOutput(GView psGV,char* fName,int fd) {
  return PsGViewOutput(psGV,fName,fd,NULL);
}

void PyGraphPsFree(GView psGV) {
  psGV->Free(psGV);
}

/* CbGraphDlgDestroy, the graph part */
void PyGraphFree(GraphDlg dlg) {
  GraphLine gl;
  Index ix;

  for (gl=Group1st(dlg->lines,&ix);gl!=NULL;gl=Next(&ix))
    DelGraphLine(gl);

  FreeGroup(dlg->lines);

  dlg->gv->Free(dlg->gv);

  Free(dlg);
}
