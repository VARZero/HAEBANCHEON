#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <unistd.h>
static uint32_t a[4096],b[4096];
static ssize_t fill(int fd,void *p,size_t size){
 size_t used=0;
 while(used<size){ssize_t n=read(fd,(char*)p+used,size-used);if(n<0&&errno==EINTR)continue;if(n<0)return -1;if(!n)break;used+=n;}
 return used;
}
int main(int argc,char **argv){
 if(argc!=3)return 2;
 int x=open(argv[1],O_RDONLY),y=open(argv[2],O_RDONLY);if(x<0||y<0)return 2;
 for(;;){
  ssize_t n=fill(x,a,sizeof a),m=fill(y,b,sizeof b);if(n<0||m<0)return 2;if(n!=m)return 1;if(!n)break;
  for(size_t i=0;i<(size_t)n/4;i++)if(a[i]!=b[i])return 1;
  for(size_t i=(size_t)n/4*4;i<(size_t)n;i++)if(((unsigned char*)a)[i]!=((unsigned char*)b)[i])return 1;
 }
 close(x);close(y);return write(1,"PASS_BLOCK_FILE_COMPARE\n",24)==24?0:2;
}
