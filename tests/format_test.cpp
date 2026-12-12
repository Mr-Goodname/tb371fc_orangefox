#include "format_checks.h"
#include "format_keydir.h"
#include <cassert>
#include <filesystem>
#include <iostream>
#include <fstream>
#include <vector>
#include <algorithm>
using namespace tb371fc17;
namespace fs = std::filesystem;
static const DataOwner owner{{{252,5},"our-uuid"},{8,15},{8,11}};
struct MountMock : MountOperations {
    bool exists=false, mounted=false, foreign=false, vold=true, busy=false;
    MappingIdentity identity=owner.mapping;
    int removed=0;
    bool MappingPresent(bool* x) override {*x=exists;return true;}
    bool CreateEmptyMapping() override {exists=true;return true;}
    bool Identity(MappingIdentity* x) override {*x=identity;return exists;}
    bool DataPresent(bool* x) override {*x=mounted;return true;}
    bool InvokeVold() override {if(foreign)identity.uuid="other";mounted=vold;return vold;}
    bool VerifyData(const MappingIdentity& x) override {return mounted && x==identity;}
    bool UnmountData() override {mounted=false;return true;}
    bool DeleteMapping() override {if(busy)return false;removed++;exists=false;return true;}
};
struct Sim {
    int fail=-1;
    std::vector<std::string> events;
    bool tick(const char* name){events.emplace_back(name);return int(events.size())!=fail;}
    bool CheckInputs(const DataOwner&){return tick("inputs");}
    bool SnapshotIdle(){return tick("snapshot");}
    bool CheckMounted(const DataOwner&){return tick("owner");}
    bool StopSharing(){return tick("mtp");}
    bool UnbindMedia(const DataOwner&){return tick("sdcard");}
    bool UnmountData(){return tick("unmount");}
    bool Detached(const DataOwner&){return tick("detached");}
    bool CheckMapping(const DataOwner&){return tick("identity");}
    bool DeleteMapping(){return tick("remove");}
    bool Released(const DataOwner&){return tick("released");}
    void ForgetMapping(){tick("forget");}
    bool Exclusive(const DataOwner&){return tick("exclusive");}
    bool FormatRaw(){return tick("mkfs");}
    bool DestroyDataKey(const DataOwner&){return tick("cleanup");}
};
void testSequence(){
    using R=FormatResult;
    Sim sim;
    assert(RunDataFormat(sim,owner)==R::Success);
    const std::vector<std::string> expected={"inputs","snapshot","owner","mtp","owner","sdcard","owner","unmount","detached","identity","remove","released","forget","inputs","snapshot","released","exclusive","mkfs","inputs","released","cleanup"};
    assert(sim.events==expected);
    for(int i=1;i<=int(expected.size());++i){
        if(expected[i-1]=="forget")continue;
        Sim x; x.fail=i;
        R want=i<=4?R::Rejected:i<18?R::RestartRequired:i==18?R::FormatFailed:R::KeyCleanupFailed;
        assert(RunDataFormat(x,owner)==want);
        assert(x.events==std::vector<std::string>(expected.begin(),expected.begin()+i));
    }
    for(int i=0;i<5;i++){
        auto o=owner;
        if(i==0)o.mapping.uuid.clear();
        if(i==1)o.raw=o.mapping.device;
        if(i==2)o.metadata=o.raw;
        if(i==3)o.metadata=o.mapping.device;
        if(i==4)o.raw={};
        Sim x;assert(RunDataFormat(x,o)==R::Rejected && x.events.empty());
    }
    std::cout<<"PASS: success ordering, 20 fault injections, 5 invalid owners\n";
}
void testMount(){
    MappingIdentity out;
    MountMock x;assert(RunMetadataMount(x,&out)==MountResult::Success && out==owner.mapping);
    assert(RunMetadataMount(x,&out)==MountResult::Rejected && out.uuid.empty() && !x.removed);
    MountMock y;y.foreign=true;assert(RunMetadataMount(y,&out)==MountResult::ResidualFailure && !y.removed && out.uuid.empty());
    MountMock z;z.vold=false;assert(RunMetadataMount(z,&out)==MountResult::CleanFailure && z.removed==1 && out.uuid.empty());
    MountMock busy;busy.vold=false;busy.busy=true;assert(RunMetadataMount(busy,&out)==MountResult::ResidualFailure && out.uuid.empty());
    const std::string root="1 0 0:1 / / rw - tmpfs tmpfs rw\n";
    auto clean=[](std::string s){std::istringstream in(s);return NoDataMounts(in,owner);};
    assert(clean(root));assert(!clean(""));assert(!clean(root+"malformed\n"));
    for (auto p:{"/data","/data/local","/sdcard","/sdcard/other"})assert(!clean(root+"2 1 8:9 / "+p+" rw - tmpfs tmpfs rw\n"));
    for(auto d:{"8:15","252:5"})assert(!clean(root+"3 1 "+d+" / /other rw - f2fs /dev/fake rw\n"));
    Mount m{{252,5},"/media/0","f2fs","/dev/block/dm-5"};assert(IsMediaBind(m,owner));m.root="/media/10";assert(!IsMediaBind(m,owner));
    std::cout<<"PASS: owner retention/rollback, UUID replacement, busy mapping, mount aliases and wrong-user bind\n";
}
void testReplacement() {
    struct Replaced : Sim {
        MountMock dm;
        bool sameNumber = false;
        bool CheckMapping(const DataOwner& o) {
            dm.exists = true;
            if (sameNumber) dm.identity.uuid = "different-instance";
            else dm.identity.device.min++;
            return SameMapping(dm,o.mapping);
        }
    };
    for (bool sameNumber : {false,true}) {
        Replaced r; r.sameNumber = sameNumber;
        assert(RunDataFormat(r,owner) == FormatResult::RestartRequired);
        assert(r.events.back()=="detached" && r.dm.exists && !r.dm.removed);
    }
    struct StillHeld : Sim {
        bool Released(const DataOwner&) { return false; }
    } held;
    assert(RunDataFormat(held,owner)==FormatResult::RestartRequired);
    assert(held.events.back()=="remove");
    std::cout << "PASS: mapper number or UUID replaced before deletion, residual mapping after deletion\n";
}
void testDirectory(const fs::path& tmp){
    const auto parent=tmp/"synthetic", key=parent/"key";assert(fs::create_directories(key));
    const auto keep=parent/"sentinel";std::ofstream(keep)<<"keep";
    for(auto n:{"version","secdiscardable","encrypted_key","keymaster_key_blob"})std::ofstream(key/n)<<"mock";
    int a=open(parent.c_str(),O_RDONLY|O_DIRECTORY), b=open(key.c_str(),O_RDONLY|O_DIRECTORY);assert(a>=0 && b>=0);
    struct stat st{};assert(fstat(a,&st)==0);KeyInventory init,other;
    assert(Inventory(a,b,st.st_dev,&init));assert(!Inventory(a,b,st.st_dev+1,&other));
    for(auto n:{"in_progress","tmp","default"}){assert(fs::create_directory(parent/n));assert(!Inventory(a,b,st.st_dev,&other));assert(fs::remove(parent/n));}
    // The initial open fd must not authorize a replacement directory or symlink.
    fs::rename(key,parent/"original");
    assert(fs::create_directory(key));
    std::ofstream(key/"sentinel")<<"other";
    assert(!InvalidateAfterFormat(a,b,init));
    assert(fs::file_size(key/"sentinel")==5 && fs::exists(parent/"original"/"version"));
    fs::rename(key,parent/"replacement");
    fs::create_directory_symlink(parent/"original",key);
    assert(!InvalidateAfterFormat(a,b,init));
    fs::remove(key); fs::rename(parent/"original",key);
    assert(Inventory(a,b,st.st_dev,&other) && other==init);
    assert(fs::file_size(parent/"replacement"/"sentinel")==5);
    fs::create_symlink(keep,key/"stretching");assert(!InvalidateAfterFormat(a,b,init));fs::remove(key/"stretching");
    fs::create_hard_link(keep,key/"stretching");assert(!Inventory(a,b,st.st_dev,&other));fs::remove(key/"stretching");
    std::ofstream(key/"unexpected")<<"x";assert(!InvalidateAfterFormat(a,b,init));fs::remove(key/"unexpected");
    fs::rename(key/"version",parent/"old");assert(!Inventory(a,b,st.st_dev,&other));std::ofstream(key/"version")<<"changed";
    assert(!InvalidateAfterFormat(a,b,init));assert(fs::exists(key/"encrypted_key"));
    assert(Inventory(a,b,st.st_dev,&other));assert(InvalidateAfterFormat(a,b,other));assert(!fs::exists(key));assert(fs::file_size(keep)==4 && fs::exists(parent/"old"));close(a);close(b);
    std::cout<<"PASS: synthetic key directory identity, unexpected files/links, replacement, metadata sibling preserved\n";
}
int main(int argc,char** argv){assert(argc==2);testSequence();testMount();testReplacement();testDirectory(argv[1]);}
