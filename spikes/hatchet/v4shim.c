#define _GNU_SOURCE
#include <dlfcn.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <string.h>
#include <errno.h>
static int (*real_socket)(int,int,int);
static int (*real_connect)(int,const struct sockaddr*,socklen_t);
static int (*real_setsockopt)(int,int,int,const void*,socklen_t);
int socket(int domain,int type,int protocol){
  if(!real_socket) real_socket=dlsym(RTLD_NEXT,"socket");
  if(domain==AF_INET6) domain=AF_INET;
  return real_socket(domain,type,protocol);
}
int connect(int fd,const struct sockaddr*addr,socklen_t len){
  if(!real_connect) real_connect=dlsym(RTLD_NEXT,"connect");
  if(addr && addr->sa_family==AF_INET6 && len>=sizeof(struct sockaddr_in6)){
    const struct sockaddr_in6*a6=(const struct sockaddr_in6*)addr;
    const unsigned char*b=a6->sin6_addr.s6_addr;
    if(memcmp(b,"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xff\xff",12)==0){
      struct sockaddr_in a4; memset(&a4,0,sizeof(a4));
      a4.sin_family=AF_INET; a4.sin_port=a6->sin6_port;
      memcpy(&a4.sin_addr.s_addr,b+12,4);
      return real_connect(fd,(struct sockaddr*)&a4,sizeof(a4));
    }
    errno=EAFNOSUPPORT; return -1;
  }
  return real_connect(fd,addr,len);
}
int setsockopt(int fd,int level,int name,const void*v,socklen_t len){
  if(!real_setsockopt) real_setsockopt=dlsym(RTLD_NEXT,"setsockopt");
  if(level==IPPROTO_IPV6) return 0;
  return real_setsockopt(fd,level,name,v,len);
}
