#include "mock.h"
#include "is_playback.h"
#include <cstdlib>
uint16_t OCR1A,TCNT1;W1C EIFR;uint8_t EIMSK=0x10,PINE=0x10;volatile int babystepsTodo[3];bool axis_known_position[3]={1,1,1},Stopped;uint8_t fanSpeed,print_percent_done_normal;uint16_t print_time_remaining_normal;float current_position[4];CS cs{{100,100,400,280}};blk110 block_buffer[16];uint8_t block_buffer_head,block_buffer_tail;Card card;MBL mbl{false,0};bool tmc2130_sg_stop_on_crash;uint8_t tmc2130_sg_crash;
double now=0,nextisr=-1;long pos[4]={0,0,0,0};int dir[4]={1,1,1,1};std::vector<std::pair<double,int>> xs;bool stopcalled=false,heatoff=false;
double pause_at=-1,resume_at=-1,stop_at=-1,pwr_at=-1;int failread=-1;std::string st;double hot=0;std::vector<std::pair<double,int>> fan;
std::vector<std::pair<double,int>> tr[4];void do_step(int p){pos[p]+=dir[p];tr[p].push_back({now,dir[p]});if(p<2)xs.push_back({now,p});}
double lcdb=0,lcdT=100,lcdn=0;double bed=0;double fa=-1,fb=-1;int fav,fbv;double pause2=-1,res2=-1;
void do_dir(int p,int v){int a=p-10;int inv[4]={1,0,1,0};dir[a]=(v==inv[a])?-1:1;}
void adv(double us){double end=now+us;while(is_playback_active){if(nextisr<0)nextisr=now+OCR1A*.5;if(nextisr>end)break;now=nextisr;is_playback_isr_step();nextisr=now+OCR1A*.5;}now=end;}
int slown=-1;double slowms=0;int SdFile::readRaw(void*b,int n){static int k=0;if(k++==slown)adv(slowms*1000);if(failread>=0&&reads++==failread)return -1;return fread(b,1,n,f);}
long st_get_position(int a){return pos[a];}
void st_set_position(long*p){for(int i=0;i<4;i++)pos[i]=p[i];} void plan_set_position_curposXYZE(){} void st_synchronize(){}
void lcd_setstatuspgm(const char*s){st=s;printf("  LCD t=%.1fms: %s\n",now/1000,s);} void lcd_return_to_status(){}
#define EV(v,f) if(v>=0&&now>=v*1000){v=-1;f;}
void lcd_update(int){EV(pause_at,is_playback_request_pause())EV(resume_at,is_playback_request_resume())EV(stop_at,is_playback_request_stop())EV(pwr_at,PINE=0)EV(pause2,is_playback_request_pause())EV(res2,is_playback_request_resume())EV(fa,(fanSpeed=fav,printf("  user fan->%d t=%.0f\n",fav,now/1000)))EV(fb,(fanSpeed=fbv,printf("  user fan->%d t=%.0f\n",fbv,now/1000)))if(lcdb>0&&now>=lcdn){lcdn=now+lcdT*1000;adv(lcdb*1000);}else adv(400);static int lf=-1;if(fanSpeed!=lf){lf=fanSpeed;printf("  fan=%d t=%.0f\n",lf,now/1000);}}
void manage_heater(){adv(50);} void manage_inactivity(bool){adv(50);} void wdt_reset(){}
void disable_heater(){heatoff=true;} void disable_x(){}void disable_y(){}void disable_e0(){} bool get_temp_error(){return 0;} unsigned long _millis(){return now/1000;} void setTargetHotend(float t){hot=t;} void setTargetBed(float t){bed=(int)t;} float degTargetHotend(uint8_t){return hot;} float degTargetBed(){return bed;}
void crashdet_use_eeprom_setting(){tmc2130_sg_stop_on_crash=1;} void print_stop(bool,bool){stopcalled=true;}
int main(int c,char**v){for(int i=2;i<c;i++){std::string s=v[i];double x=atof(s.substr(s.find('=')+1).c_str());if(s[0]=='p')pause_at=x;if(s[0]=='r')resume_at=x;if(s[0]=='s')stop_at=x;if(s[0]=='w')pwr_at=x;if(s[0]=='f')failread=x;if(s[0]=='m'){mbl.active=1;mbl.off=x;pos[2]=lround(x*400);}if(s[0]=='x')pos[0]=x;if(s[0]=='l')lcdb=x;if(s[0]=='o')lcdn=x*1000;if(s[0]=='T')lcdT=x;if(s[0]=='q')pause2=x;if(s[0]=='R')res2=x;if(s[0]=='D')slown=x;if(s[0]=='S')slowms=x;if(s[0]=='P'){pos[0]=5000;pos[1]=5000;pos[2]=10000;}if(s[0]=='W'){WX=x;pos[0]=lround(x*100);}if(s[0]=='a'){fa=x;fav=atoi(strchr(v[i],',')+1);}if(s[0]=='b'){fb=x;fbv=atoi(strchr(v[i],',')+1);}}
 long p0[4];memcpy(p0,pos,sizeof p0);
 long before[4];int r=is_playback_run(v[1]);
 printf("ret=%d t=%.1fms print_stop=%d heatoff=%d final(XYZE set)=%ld,%ld,%ld,%ld\n",r,now/1000,stopcalled,heatoff,pos[0],pos[1],pos[2],pos[3]);
 // physical X steps count
 FILE*g=fopen("all.txt","w");for(int a=0;a<4;a++)for(auto&q:tr[a])fprintf(g,"%d %.1f %d\n",a,q.first,q.second);fclose(g);FILE*f=fopen("steps.txt","w");for(auto&q:xs)fprintf(f,"%.1f %d\n",q.first,q.second);}
