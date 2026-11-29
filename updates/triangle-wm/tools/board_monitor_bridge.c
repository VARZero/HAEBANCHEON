/* Persistent UART-to-BWM1 relay. All geometry and protocol values remain integer
 * bytes on the board; the host builds requests and decodes replies. */
#define _DEFAULT_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/un.h>
#include <termios.h>
#include <unistd.h>

static struct termios saved;static int terminal_saved,connection=-1;
static volatile sig_atomic_t stopped;
static unsigned char request[2048],response[65544];
static char line[4097],reply[131110];
static void restore(void){if(terminal_saved)tcsetattr(0,TCSANOW,&saved);}
static void stop(int signum){(void)signum;stopped=1;}
static uint32_t word(const unsigned char*p){return (uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static int transfer(int fd,void*buffer,size_t bytes,int writing){
 unsigned char*p=buffer;while(bytes&&!stopped){ssize_t n=writing?write(fd,p,bytes):read(fd,p,bytes);if(n<0&&errno==EINTR)continue;if(n<=0)return -1;p+=n;bytes-=n;}return bytes?-1:0;
}
static int hex(unsigned c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:c>='A'&&c<='F'?c-'A'+10:-1;}
static int relay(size_t count){
 if(count<17||line[0]!='@'||(count-1)%2)return -1;
 size_t bytes=(count-1)/2;if(bytes>sizeof(request))return -1;
 for(size_t i=0;i<bytes;i++){int hi=hex(line[1+i*2]),lo=hex(line[2+i*2]);if(hi<0||lo<0)return -1;request[i]=(hi<<4)|lo;}
 if(word(request)!=0x314d5742||!word(request+4)||word(request+4)!=bytes-8)return -1;
 if(transfer(connection,request,bytes,1)||transfer(connection,response,8,0))return -1;
 uint32_t size=word(response+4);if(word(response)!=0x314d5742||!size||size>65536||transfer(connection,response+8,size,0))return -1;
 static const char digits[]="0123456789abcdef";memcpy(reply,"BRIDGE_REPLY ",13);
 for(size_t i=0;i<size+8;i++){reply[13+i*2]=digits[response[i]>>4];reply[14+i*2]=digits[response[i]&15];}
 reply[13+(size+8)*2]='\n';return transfer(1,reply,14+(size+8)*2,1);
}
int main(int argc,char**argv){
 const char*path=argc==2?argv[1]:"/tmp/bosio-wm.sock.control";
 if(argc>2)return 2;
 signal(SIGPIPE,SIG_IGN);struct sigaction action={0};action.sa_handler=stop;sigemptyset(&action.sa_mask);sigaction(SIGINT,&action,NULL);sigaction(SIGTERM,&action,NULL);atexit(restore);
 connection=socket(AF_UNIX,SOCK_STREAM,0);struct sockaddr_un addr={.sun_family=AF_UNIX};
 if(connection<0||strlen(path)>=sizeof(addr.sun_path))return 1;strcpy(addr.sun_path,path);
 if(connect(connection,(struct sockaddr*)&addr,sizeof(addr))){perror("connect WM");return 1;}
 struct timeval timeout={30,0};setsockopt(connection,SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof(timeout));setsockopt(connection,SOL_SOCKET,SO_SNDTIMEO,&timeout,sizeof(timeout));
 if(isatty(0)){if(tcgetattr(0,&saved))return 1;terminal_saved=1;struct termios raw=saved;cfmakeraw(&raw);raw.c_lflag|=ISIG;if(tcsetattr(0,TCSANOW,&raw))return 1;}
 if(transfer(1,"BRIDGE_READY\n",13,1))return 1;
 size_t used=0;int status=0;
 while(!stopped){char input[256];ssize_t n=read(0,input,sizeof(input));if(n<0&&errno==EINTR)continue;if(n<=0)break;
  for(ssize_t i=0;i<n;i++){
   unsigned char c=input[i];if(c==3){stopped=1;break;}
   if(c=='\n'||c=='\r'){
    if(!used)continue;
    if(used==4&&!memcmp(line,"quit",4)){stopped=1;break;}
    if(relay(used)){status=1;stopped=1;break;}used=0;
   }else if(used<sizeof(line)-1)line[used++]=c;
   else{status=1;stopped=1;break;}
  }
 }
 close(connection);restore();terminal_saved=0;
 /* stopped may be set; this final marker must still be written. */
 ssize_t final_written=write(1,"BRIDGE_EXIT\n",12);(void)final_written;return status;
}
